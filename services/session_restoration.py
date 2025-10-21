"""
Session Restoration for LangGraph - Simplified Architecture
===========================================================

Restores complete project state for LangGraph agents with PostgreSQL checkpointer.

KEY CHANGES FOR LANGGRAPH:
- Uses LangGraph's built-in checkpointer for session state
- File restoration remains the same (load from DB → write to E2B)
- No manual session management (LangGraph handles this via thread_id)
- Compatible with PostgresSaver checkpointer
- Enhanced error handling with structured responses

Architecture Flow:
1. Get project files from database using project_id
2. Get or create E2B sandbox using multi-tenant manager
3. Write all files to sandbox (triggers dependency watcher)
4. Auto-install dependencies via file system watchers
5. Session ready for LangGraph agent!

LangGraph Integration:
- Agent state managed by checkpointer (PostgresSaver)
- thread_id = project_id for session continuity
- File restoration is separate from conversation state
- Sandbox is persistent across agent invocations
"""

import logging
from datetime import datetime, UTC
from typing import Dict, Any, List, Optional
import asyncio

# Import simplified database adapter
from db.service import db_service

# Import sandbox manager - using multi-tenant manager
from sandbox_manager import (
    get_user_sandbox,
    get_multi_tenant_manager,
    MultiTenantSandboxManager,
)

logger = logging.getLogger(__name__)

# =============================================================================
# ERROR CLASSES (Same as before - unchanged)
# =============================================================================


class SessionRestorationError(Exception):
    """
    Enhanced session restoration error with structured information for AI systems.
    """

    def __init__(
        self,
        message: str,
        error_type: str = "unknown",
        ai_context: str = None,
        retry_possible: bool = True,
        user_action_required: str = None,
        system_action_required: str = None,
        severity: str = "medium",
        metadata: Dict[str, Any] = None,
    ):
        super().__init__(message)
        self.error_type = error_type
        self.message = message
        self.ai_context = ai_context or "No additional context available"
        self.retry_possible = retry_possible
        self.user_action_required = user_action_required
        self.system_action_required = system_action_required
        self.severity = severity
        self.metadata = metadata or {}
        self.timestamp = datetime.now(UTC).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for API responses and logging"""
        return {
            "error_type": self.error_type,
            "message": self.message,
            "ai_context": self.ai_context,
            "retry_possible": self.retry_possible,
            "user_action_required": self.user_action_required,
            "system_action_required": self.system_action_required,
            "severity": self.severity,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }

    def for_ai_debug(self) -> str:
        """Generate AI-friendly debug information"""
        return f"""
ERROR ANALYSIS FOR AI SYSTEM:
- Error Type: {self.error_type}
- Severity: {self.severity}
- Context: {self.ai_context}
- Retry Possible: {self.retry_possible}
- User Action: {self.user_action_required or 'None required'}
- System Action: {self.system_action_required or 'None required'}
- Message: {self.message}
- Metadata: {self.metadata}
- Timestamp: {self.timestamp}
"""


class DatabaseRestorationError(SessionRestorationError):
    """Database-related restoration errors"""

    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("error_type", "database_error")
        kwargs.setdefault("ai_context", "Database operation failed during restoration")
        super().__init__(message, **kwargs)


class SandboxRestorationError(SessionRestorationError):
    """E2B sandbox-related restoration errors"""

    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("error_type", "sandbox_error")
        kwargs.setdefault(
            "ai_context", "E2B sandbox operation failed during restoration"
        )
        super().__init__(message, **kwargs)


class FileRestorationError(SessionRestorationError):
    """File system-related restoration errors"""

    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("error_type", "file_error")
        kwargs.setdefault("ai_context", "File operation failed during restoration")
        super().__init__(message, **kwargs)


# =============================================================================
# MAIN RESTORATION CLASS (Updated for LangGraph)
# =============================================================================


class SessionRestorationLangGraph:
    """
    Service for restoring project files for LangGraph agents.

    LANGGRAPH CHANGES:
    - Session state managed by LangGraph checkpointer (not here)
    - Only handles file restoration to E2B sandbox
    - Agent conversation history managed by PostgresSaver
    - thread_id = project_id for continuity
    """

    def __init__(self, user_id: str, project_id: str):
        """
        Initialize restoration service.

        Args:
            user_id: User identifier
            project_id: Project identifier (also used as thread_id in LangGraph)
        """
        self.user_id = user_id
        self.project_id = project_id
        self.sandbox = None
        self.restoration_log = []

    async def restore_project_files(self) -> Dict[str, Any]:
        """
        Restore project files to E2B sandbox for LangGraph agent.

        Note: This does NOT restore conversation history - that's handled
        by LangGraph's checkpointer when you invoke the agent with the
        same thread_id.

        Returns:
            Restoration status with file counts and sandbox instance
        """
        try:
            logger.info(
                f"[RESTORE-LANGGRAPH] Starting file restoration for {self.user_id}/{self.project_id}"
            )

            result = {
                "status": "restoring",
                "user_id": self.user_id,
                "project_id": self.project_id,
                "thread_id": self.project_id,  # For LangGraph continuity
                "framework": "langgraph",
                "started_at": datetime.now(UTC).isoformat(),
                "sandbox_created": False,
                "files_restored": 0,
                "dependency_files_detected": [],
                "errors": [],
                "file_errors": [],
            }

            # Store reference for file error tracking
            self._current_result = result

            # Step 1: Get project info
            project_info = await self._get_project_info()
            if project_info:
                result["project_info"] = {
                    "name": project_info.get("name", "Unnamed Project"),
                    "status": project_info.get("status", "unknown"),
                    "last_active": project_info.get("last_active"),
                }

            # Step 2: Get or create sandbox
            self.sandbox = await self._get_or_create_sandbox()
            if not self.sandbox:
                raise SessionRestorationError("Failed to get/create E2B sandbox")

            result["sandbox_created"] = True
            result["sandbox_id"] = getattr(self.sandbox, "id", "unknown")
            logger.info(f"[RESTORE-LANGGRAPH] Sandbox ready: {result['sandbox_id']}")

            # Step 3: Load files from database
            files = await self._load_project_files()

            if not files:
                logger.warning(
                    f"[RESTORE-LANGGRAPH] No files found for project {self.project_id}"
                )
                result["status"] = "completed"
                result["message"] = "No files to restore (new project)"
                result["sandbox"] = self.sandbox
                return result

            logger.info(f"[RESTORE-LANGGRAPH] Loaded {len(files)} files from database")

            # Step 4: Restore files to sandbox
            restored_files = await self._restore_files_to_sandbox(files)
            result["files_restored"] = len(restored_files)
            result["restored_files"] = restored_files

            # Step 5: Detect dependency files
            dependency_files = self._detect_dependency_files(restored_files)
            result["dependency_files_detected"] = dependency_files

            # Step 6: Update project status
            await self._update_project_status()

            # Step 7: Handle dependencies
            if dependency_files:
                logger.info(f"[RESTORE-LANGGRAPH] Dependency files: {dependency_files}")
                await asyncio.sleep(2)  # Wait for watcher
                result["dependency_status"] = "installation_triggered"
                result["message"] = (
                    f"Restored {len(restored_files)} files. Dependencies installing."
                )
            else:
                result["dependency_status"] = "none"
                result["message"] = (
                    f"Restored {len(restored_files)} files. No dependencies detected."
                )

            # Final status
            result["status"] = "completed"
            result["completed_at"] = datetime.now(UTC).isoformat()
            result["sandbox"] = self.sandbox

            logger.info(
                f"[RESTORE-LANGGRAPH] ✅ File restoration completed for {self.project_id}"
            )

            return result

        except SessionRestorationError as e:
            logger.error(f"[RESTORE-LANGGRAPH] ❌ Restoration failed: {e.message}")
            return {
                "status": "error",
                "framework": "langgraph",
                "error_details": e.to_dict(),
                "ai_debug_info": e.for_ai_debug(),
                "recovery_suggestions": self._get_recovery_suggestions(e),
                "restoration_log": self.restoration_log,
            }

        except Exception as e:
            logger.error(f"[RESTORE-LANGGRAPH] ❌ Unexpected error: {e}")
            unexpected_error = SessionRestorationError(
                message=f"Unexpected error during restoration: {str(e)}",
                error_type="unexpected_error",
                ai_context="Unhandled exception in LangGraph file restoration",
                retry_possible=False,
                severity="critical",
            )

            return {
                "status": "error",
                "framework": "langgraph",
                "error_details": unexpected_error.to_dict(),
                "restoration_log": self.restoration_log,
            }

    # =============================================================================
    # HELPER METHODS (Same as before, just renamed _get_or_create_sandbox)
    # =============================================================================

    async def _get_project_info(self) -> Optional[Dict[str, Any]]:
        """Get project information"""
        try:
            project_data = await db_service.get_project(self.project_id)
            if project_data:
                self.restoration_log.append(
                    f"Found project: {project_data.get('name', 'Unnamed')}"
                )
                return project_data
            else:
                self.restoration_log.append(f"Project {self.project_id} not found")
                return None
        except Exception as e:
            logger.warning(f"[RESTORE-LANGGRAPH] Could not get project info: {e}")
            self.restoration_log.append(f"Warning: Could not get project info - {e}")
            return None

    async def _get_or_create_sandbox(self):
        """Get existing or create new E2B sandbox"""
        try:
            # Use multi-tenant sandbox manager (handles persistence)
            sandbox = await get_user_sandbox(self.user_id, self.project_id)
            sandbox_id = getattr(
                sandbox, "sandbox_id", getattr(sandbox, "id", "unknown")
            )

            self.restoration_log.append(
                f"Got sandbox via MultiTenantSandboxManager: {sandbox_id}"
            )

            logger.info(f"[RESTORE-LANGGRAPH] Sandbox ready: {sandbox_id}")
            return sandbox

        except Exception as e:
            logger.error(f"[RESTORE-LANGGRAPH] Failed to get/create sandbox: {e}")
            raise SandboxRestorationError(
                message=f"E2B sandbox setup failed: {e}",
                error_type="sandbox_creation_error",
                retry_possible=True,
                severity="high",
            )

    async def _load_project_files(self) -> Dict[str, Dict[str, Any]]:
        """Load all project files from database"""
        try:
            files_data = await db_service.get_project_files(self.project_id)

            if not files_data or not files_data.get("files"):
                return {}

            files = files_data["files"]
            self.restoration_log.append(f"Loaded {len(files)} files from database")

            return files

        except Exception as e:
            logger.error(f"[RESTORE-LANGGRAPH] Failed to load files: {e}")
            raise DatabaseRestorationError(
                message=f"Database query failed: {e}",
                error_type="database_query_error",
                retry_possible=True,
                severity="high",
            )

    async def _restore_files_to_sandbox(
        self, files: Dict[str, Dict[str, Any]]
    ) -> List[str]:
        """Write all files to E2B sandbox"""
        restored_files = []

        for file_path, file_data in files.items():
            try:
                content = file_data.get("content", "")
                normalized_path = file_path.lstrip("/")

                if not normalized_path.startswith("home/user/code/"):
                    full_path = f"/home/user/code/{normalized_path}"
                else:
                    full_path = f"/{normalized_path}"

                # Create directory
                directory = full_path.rsplit("/", 1)[0]
                try:
                    await self.sandbox.commands.run(f"mkdir -p {directory}")
                except Exception:
                    pass

                # Write file
                await self.sandbox.files.write(full_path, content)
                restored_files.append(full_path)
                self.restoration_log.append(f"Restored: {full_path}")

                logger.debug(
                    f"[RESTORE-LANGGRAPH] ✅ Wrote {full_path} ({len(content)} bytes)"
                )

            except Exception as e:
                error_msg = f"Failed to restore {file_path}: {e}"
                self.restoration_log.append(f"ERROR: {error_msg}")
                logger.error(f"[RESTORE-LANGGRAPH] {error_msg}")

                if hasattr(self, "_current_result"):
                    if "file_errors" not in self._current_result:
                        self._current_result["file_errors"] = []
                    self._current_result["file_errors"].append(
                        {
                            "file_path": file_path,
                            "error_message": str(e),
                        }
                    )

        logger.info(
            f"[RESTORE-LANGGRAPH] Restored {len(restored_files)}/{len(files)} files"
        )
        return restored_files

    async def _update_project_status(self) -> None:
        """Update project status to active"""
        try:
            await db_service.update_project_status(
                project_id=self.project_id, status="active"
            )
            self.restoration_log.append("Updated project status to active")
        except Exception as e:
            logger.warning(f"[RESTORE-LANGGRAPH] Could not update status: {e}")

    def _detect_dependency_files(self, restored_files: List[str]) -> List[str]:
        """Detect dependency files"""
        dependency_files = []
        for file_path in restored_files:
            if file_path.endswith("package.json"):
                dependency_files.append(f"npm (package.json at {file_path})")
            elif file_path.endswith("requirements.txt"):
                dependency_files.append(f"pip (requirements.txt at {file_path})")
            elif file_path.endswith("Pipfile"):
                dependency_files.append(f"pipenv (Pipfile at {file_path})")
            elif file_path.endswith(("poetry.lock", "pyproject.toml")):
                dependency_files.append(f"poetry (at {file_path})")
            elif file_path.endswith("yarn.lock"):
                dependency_files.append(f"yarn (yarn.lock at {file_path})")
            elif file_path.endswith("pnpm-lock.yaml"):
                dependency_files.append(f"pnpm (pnpm-lock.yaml at {file_path})")
        return dependency_files

    def _get_recovery_suggestions(self, error: SessionRestorationError) -> List[str]:
        """Get recovery suggestions based on error type"""
        suggestions = {
            "database_connection_failure": [
                "Check database server status",
                "Verify connection string",
                "Retry in 30 seconds",
            ],
            "sandbox_creation_error": [
                "Check E2B service status",
                "Verify E2B API key",
                "Wait and retry",
            ],
            "file_error": [
                "Check sandbox permissions",
                "Verify file paths",
                "Retry operation",
            ],
        }

        return suggestions.get(error.error_type, ["Check logs", "Retry operation"])


# =============================================================================
# PUBLIC API FOR LANGGRAPH
# =============================================================================


async def restore_project_for_langgraph(
    user_id: str, project_id: str
) -> Dict[str, Any]:
    """
    Restore project files for LangGraph agent.

    This only restores FILES from database to E2B sandbox.
    Conversation history is automatically handled by LangGraph's
    checkpointer when you use the same thread_id.

    Args:
        user_id: User identifier
        project_id: Project identifier (use as thread_id in agent.invoke())

    Returns:
        Restoration result with sandbox instance

    Example:
        ```
        # In your FastAPI endpoint
        from langgraph.checkpoint.postgres import PostgresSaver
        from context.global_context import create_config

        # Restore files to sandbox
        result = await restore_project_for_langgraph("user_123", "project_456")

        if result["status"] == "completed":
            sandbox = result["sandbox"]

            # Create config for agent (thread_id = project_id)
            config = create_config(
                user_id="user_123",
                project_id="project_456",
                session_id="project_456"  # Same as project_id
            )

            # Invoke agent (conversation history auto-loaded by checkpointer)
            response = agent.invoke(
                {"messages": [("user", "Continue where we left off")]},
                config  # LangGraph loads conversation history automatically!
            )
        ```
    """
    try:
        restoration = SessionRestorationLangGraph(user_id, project_id)
        result = await restoration.restore_project_files()
        return result

    except Exception as e:
        logger.error(f"[RESTORE-API-LANGGRAPH] File restoration failed: {e}")
        return {
            "status": "error",
            "framework": "langgraph",
            "error": str(e),
            "message": "Failed to restore project files for LangGraph",
        }


# Export main function
__all__ = [
    "restore_project_for_langgraph",
    "SessionRestorationLangGraph",
]
