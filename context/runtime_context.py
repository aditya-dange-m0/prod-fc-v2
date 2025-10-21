"""
Runtime Context for LangChain v1 create_agent.

Integrates with existing database infrastructure:
- db.models (User, Project, ProjectFile, etc.)
- db.service (DatabaseService)
- db.data_access (Repositories)

Architecture:
- Project ID = Session ID = Thread ID
- Coordinates with DatabaseService
- Used for LangChain v1 context= parameter
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, TYPE_CHECKING
from datetime import datetime, UTC
import logging

if TYPE_CHECKING:
    from db.models import Project, User
    from db.service import DatabaseService

logger = logging.getLogger(__name__)

# =============================================================================
# RUNTIME CONTEXT
# =============================================================================


@dataclass
class RuntimeContext:
    """
    Runtime context for LangChain v1 agent execution.

    Key Design:
    - project_id == session_id == thread_id (all the same!)
    - Integrates with db.service.DatabaseService
    - Static during agent invocation
    - Passed via context= parameter to agent.ainvoke()

    Usage:
        # Create context
        context = RuntimeContext.for_project(
            user_id="user_123",
            project_id="proj_abc"
        )

        # Pass to agent
        result = await agent.ainvoke(state, context=context)

        # Access in tools (LangChain v1)
        from langgraph.runtime import get_runtime

        @tool
        def my_tool():
            runtime = get_runtime(RuntimeContext)
            project_id = runtime.context.project_id
    """

    # =========================================================================
    # CORE IDENTITY (Required)
    # =========================================================================

    user_id: str
    """Database User.id"""

    project_id: str
    """
    Database Project.id
    
    CRITICAL: This is used as:
    - Database primary key (Project.id)
    - LangChain thread_id (for checkpointer)
    - E2B sandbox identifier
    - PostgresStore namespace key
    """

    @property
    def session_id(self) -> str:
        """Alias for project_id (compatibility)"""
        return self.project_id

    @property
    def thread_id(self) -> str:
        """LangChain thread_id (same as project_id)"""
        return self.project_id

    # =========================================================================
    # PROJECT METADATA (Loaded from Database)
    # =========================================================================

    project_name: Optional[str] = None
    """Human-readable project name (from Project.name)"""

    project_description: Optional[str] = None
    """Project description (from Project.description)"""

    # =========================================================================
    # E2B SANDBOX (From Database)
    # =========================================================================

    sandbox_id: Optional[str] = None
    """E2B sandbox ID (from Project.active_sandbox_id)"""

    sandbox_state: str = "none"
    """
    Sandbox state (from Project.sandbox_state)
    Values: 'running' | 'paused' | 'killed' | 'none'
    """

    @property
    def sandbox_active(self) -> bool:
        """Whether sandbox is currently running"""
        return self.sandbox_state == "running"

    # =========================================================================
    # SESSION STATUS (From Database)
    # =========================================================================

    session_status: str = "active"
    """
    Session status (from Project.status)
    Values: 'active' | 'paused' | 'ended'
    """

    last_active: Optional[datetime] = None
    """Last activity timestamp (from Project.last_active)"""

    # =========================================================================
    # CONFIGURATION
    # =========================================================================

    environment: str = "development"
    """Environment: 'development' | 'staging' | 'production'"""

    debug_mode: bool = False
    """Enable debug logging"""

    max_iterations: int = 25
    """Maximum agent iterations"""

    # =========================================================================
    # TIMESTAMPS
    # =========================================================================

    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    """When this context was created"""

    # =========================================================================
    # FLEXIBLE EXTENSIONS
    # =========================================================================

    metadata: Dict[str, Any] = field(default_factory=dict)
    """Flexible metadata for extensions"""

    # =========================================================================
    # FACTORY: CREATE FROM USER/PROJECT IDS
    # =========================================================================

    @classmethod
    def for_project(
        cls,
        user_id: str,
        project_id: str,
        project_name: Optional[str] = None,
        **overrides,
    ) -> "RuntimeContext":
        """
        Create RuntimeContext for a project (simple factory).

        Use this when you already have user_id and project_id.

        Args:
            user_id: User identifier
            project_id: Project identifier (becomes thread_id)
            project_name: Optional project name
            **overrides: Override any context fields

        Returns:
            RuntimeContext ready for agent invocation

        Example:
            context = RuntimeContext.for_project(
                user_id="user_123",
                project_id="proj_abc",
                project_name="Todo App"
            )

            result = await agent.ainvoke(state, context=context)
        """
        return cls(
            user_id=user_id,
            project_id=project_id,
            project_name=project_name,
            sandbox_state="none",
            session_status="active",
            **overrides,
        )

    # =========================================================================
    # FACTORY: LOAD FROM DATABASE
    # =========================================================================

    @classmethod
    async def from_database(
        cls, user_id: str, project_id: str, db_service: "DatabaseService", **overrides
    ) -> "RuntimeContext":
        """
        Create RuntimeContext by loading from database.

        Args:
            user_id: User identifier
            project_id: Project identifier
            db_service: DatabaseService instance
            **overrides: Override any context fields

        Returns:
            RuntimeContext loaded from database

        Raises:
            ValueError: If project not found or doesn't belong to user

        Example:
            from db.service import db_service

            # Load context from database
            context = await RuntimeContext.from_database(
                user_id="user_123",
                project_id="proj_abc",
                db_service=db_service
            )

            # Use with agent
            result = await agent.ainvoke(state, context=context)
        """
        # Load project from database
        project_data = await db_service.get_project(project_id)

        if not project_data:
            raise ValueError(f"Project not found: {project_id}")

        if project_data["user_id"] != user_id:
            raise ValueError(f"Project {project_id} does not belong to user {user_id}")

        # Create context from database data
        return cls(
            user_id=project_data["user_id"],
            project_id=project_data["project_id"],
            project_name=project_data["name"],
            project_description=project_data["description"],
            sandbox_id=project_data["active_sandbox_id"],
            sandbox_state=project_data["sandbox_state"],
            session_status=project_data["status"],
            last_active=project_data["last_active"],
            **overrides,
        )

    # =========================================================================
    # FACTORY: ENSURE PROJECT EXISTS
    # =========================================================================

    @classmethod
    async def ensure_project(
        cls,
        user_id: str,
        project_id: str,
        db_service: "DatabaseService",
        project_name: Optional[str] = None,
        **overrides,
    ) -> "RuntimeContext":
        """
        Ensure project exists in database, create if not.

        This is the MAIN method for initializing a session.

        Args:
            user_id: User identifier
            project_id: Project identifier (pre-generated UUID)
            db_service: DatabaseService instance
            project_name: Optional project name
            **overrides: Override any context fields

        Returns:
            RuntimeContext with project guaranteed to exist

        Example:
            from db.service import db_service
            import uuid

            # Generate project ID
            project_id = str(uuid.uuid4())

            # Ensure project exists and get context
            context = await RuntimeContext.ensure_project(
                user_id="user_123",
                project_id=project_id,
                db_service=db_service,
                project_name="Todo App"
            )

            # Use with agent (project is created in DB if needed)
            result = await agent.ainvoke(initial_state, context=context)
        """
        # Ensure project exists (creates if not)
        await db_service.create_project(
            user_id=user_id,
            project_id=project_id,
            project_name=project_name or f"Project {project_id[:8]}",
        )

        # Load context from database
        return await cls.from_database(
            user_id=user_id, project_id=project_id, db_service=db_service, **overrides
        )

    # =========================================================================
    # VALIDATION & UTILITIES
    # =========================================================================

    def is_valid(self) -> bool:
        """Check if context has minimum required fields"""
        return bool(self.user_id and self.project_id)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            elif isinstance(value, dict) and value:
                result[key] = value.copy()
            else:
                result[key] = value
        return result

    def get_summary(self) -> Dict[str, Any]:
        """Get essential context summary"""
        return {
            "identity": {
                "user_id": self.user_id,
                "project_id": self.project_id,
                "thread_id": self.thread_id,
            },
            "project": {
                "name": self.project_name,
                "status": self.session_status,
            },
            "sandbox": {
                "id": self.sandbox_id,
                "state": self.sandbox_state,
                "active": self.sandbox_active,
            },
            "config": {
                "environment": self.environment,
                "debug_mode": self.debug_mode,
                "max_iterations": self.max_iterations,
            },
        }

    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata value"""
        self.metadata[key] = value

    def get_metadata(self, key: str, default: Any = None) -> Any:
        """Get metadata value"""
        return self.metadata.get(key, default)


# =============================================================================
# HELPER: ACCESS CONTEXT IN TOOLS/MIDDLEWARE
# =============================================================================


def get_runtime_context() -> RuntimeContext:
    """
    Get RuntimeContext inside tools or middleware.

    Usage in tools:
        from langgraph.runtime import get_runtime
        from context.runtime_context import RuntimeContext

        @tool
        def my_tool():
            runtime = get_runtime(RuntimeContext)
            project_id = runtime.context.project_id
            user_id = runtime.context.user_id

    Returns:
        RuntimeContext from current runtime
    """
    from langgraph.runtime import get_runtime

    runtime = get_runtime(RuntimeContext)
    return runtime.context


# =============================================================================
# DATABASE SYNC HELPER
# =============================================================================


async def sync_context_to_db(
    context: RuntimeContext, db_service: "DatabaseService"
) -> None:
    """
    Sync runtime context changes back to database.

    Updates:
    - Project.sandbox_state (if changed)
    - Project.active_sandbox_id (if changed)
    - Project.status (if changed)
    - Project.last_active (always)

    Args:
        context: RuntimeContext with updates
        db_service: DatabaseService instance

    Example:
        from db.service import db_service

        # After agent invocation
        await sync_context_to_db(context, db_service)
    """
    # Update sandbox if changed
    await db_service.update_project_sandbox(
        project_id=context.project_id,
        sandbox_id=context.sandbox_id,
        state=context.sandbox_state,
    )

    # Update status if changed
    await db_service.update_project_status(
        project_id=context.project_id,
        status=context.session_status,
        ended_at=datetime.now(UTC) if context.session_status == "ended" else None,
    )

    logger.info(f"✅ Synced context to database: {context.project_id}")


# =============================================================================
# VALIDATION HELPERS
# =============================================================================


def require_context(context: Optional[RuntimeContext] = None) -> RuntimeContext:
    """
    Validate context is properly set.

    Args:
        context: Optional context to validate

    Returns:
        Valid RuntimeContext

    Raises:
        RuntimeError: If context is not set or invalid
    """
    if context is None:
        raise RuntimeError(
            "Runtime context not set. " "Pass context= parameter to agent.invoke()"
        )

    if not context.is_valid():
        raise RuntimeError(
            f"Runtime context not properly set. "
            f"user_id={context.user_id}, project_id={context.project_id}"
        )

    return context
