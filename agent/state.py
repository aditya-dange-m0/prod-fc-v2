"""
Agent state schema for full-stack development agent.

"""

from typing import TypedDict, Optional, Annotated
from typing_extensions import NotRequired
from langchain.agents import AgentState


class FullStackAgentState(AgentState):
    """
    State schema for full-stack development agent.

    """

    # =========================================================================
    # CATEGORY 1: MULTI-TENANT CONTEXT
    # =========================================================================
    # Set ONCE at invocation, never changes during session
    # These identify WHO is running the agent and for WHAT project
    # =========================================================================

    user_id: NotRequired[str]
    """User identifier for multi-tenant isolation"""

    project_id: NotRequired[str]
    """Project identifier for context and memory isolation"""

    session_id: NotRequired[str]
    """Session identifier for checkpoint retrieval"""

    # =========================================================================
    # CATEGORY 2: WORKFLOW TRACKING
    # =========================================================================
    # Updated by: MetadataExtractorMiddleware (from XML <phase> tag)
    # Tracks WHERE the agent is in the development process
    # =========================================================================

    current_phase: NotRequired[str]
    """
    Current development phase.
    
    Values: 'planning' | 'backend_dev' | 'frontend_dev' | 'testing' | 'integration'
    
    Updated from: <phase> XML tag in agent responses
    Used for: Dynamic prompts, context injection, progress tracking
    """

    next_steps: NotRequired[list[str]]
    """
    List of concrete next actions planned by agent.
    
    Updated from: <next_steps> XML tag in agent responses
    Used for: UI progress display, recovery after interruption
    """

    recent_thinking: NotRequired[list[dict]]
    """
    Last 5 thoughts from agent (lightweight memory).
    
    Structure:
        [{
            'thinking': str,      # 2-3 sentence reasoning
            'phase': str,         # Phase when thought occurred
            'iteration': int,     # Iteration number
            'timestamp': str      # ISO timestamp
        }, ...]
    
    Updated from: <thinking> XML tag in agent responses
    Used for: Quick context retrieval, debugging, continuity
    Size: Capped at 5 entries (oldest removed)
    """

    # =========================================================================
    # CATEGORY 3: ERROR HANDLING
    # =========================================================================
    # Updated by: MetadataExtractorMiddleware (from XML <error> tag)
    # Tracks errors and implements circuit breaker pattern
    # =========================================================================

    error_count: NotRequired[int]
    """
    Consecutive error count (circuit breaker).
    
    Incremented: When <error> tag present in response
    Reset to 0: When no error in response
    Used for: Stop agent after N consecutive failures
    """

    last_error: NotRequired[Optional[dict]]
    """
    Most recent error details.
    
    Structure:
        {
            'description': str,   # Error description
            'severity': str,      # 'low' | 'medium' | 'high' | 'critical'
            'timestamp': str      # ISO timestamp
        }
    
    Updated from: <error> XML tag in agent responses
    Used for: Error recovery, debugging, logging
    """

    # =========================================================================
    # CATEGORY 4: CONTEXT MANAGEMENT
    # =========================================================================
    # Updated by: Built-in middleware (SummarizationMiddleware)
    # Manages conversation memory and prevents context overflow
    # =========================================================================

    conversation_summary: NotRequired[str]
    """
    Rolling summary of conversation when messages are trimmed.
    
    Updated by: SummarizationMiddleware (when token limit hit)
    Used for: Preserve context after message trimming
    Contains: Key decisions, files modified, bugs fixed, project state
    """

    iteration_count: NotRequired[int]
    """
    Total LLM calls in this session.
    
    Updated by: IterationTrackerMiddleware (before each model call)
    Used for: Debugging, cost tracking, trigger periodic summarization
    """

    last_summarized_at: NotRequired[int]
    """
    Iteration number when last summarization occurred.
    
    Updated by: SummarizationMiddleware (after summarization)
    Used for: Determine when next summarization needed
    """

    # =========================================================================
    # CATEGORY 5: FILE & SERVICE TRACKING
    # =========================================================================
    # Updated by: File/Command tools (when they perform operations)
    # Tracks agent's work in the E2B sandbox
    # =========================================================================

    working_directory: NotRequired[str]
    """
    Current working directory in E2B sandbox.
    
    Default: '/workspace'
    Updated by: File tools (change_directory, etc.)
    Used for: Resolve relative paths, context in prompts
    """

    active_files: NotRequired[list[str]]
    """
    Recently accessed files (last 10).
    
    Updated by: File/edit tools (read_file, write_file, edit_file)
    Used for: Context injection, "what was I working on?"
    Size: Capped at 10 entries (oldest removed)
    """

    service_pids: NotRequired[dict[str, int]]
    """
    Running background services (dev servers, etc.).
    
    Structure:
        {
            'fastapi_dev': 1234,
            'react_dev': 5678
        }
    
    Updated by: Command tools (run_service, stop_service)
    Used for: Track running processes, stop services cleanly
    """

    # =========================================================================
    # CATEGORY 6: METRICS & ANALYTICS
    # =========================================================================
    # Updated by: TokenTrackerMiddleware (after each model call)
    # Tracks resource usage for cost monitoring and optimization
    # =========================================================================

    tokens_used: NotRequired[dict]
    """
    Token usage tracking across the session.
    
    Structure:
        {
            'total_input': int,       # Total input tokens
            'total_output': int,      # Total output tokens
            'total_cost': float,      # Estimated cost in USD
            'by_model': {             # Per-model breakdown
                'claude-sonnet-4': {
                    'input': int,
                    'output': int,
                    'calls': int
                }
            }
        }
    
    Updated by: TokenTrackerMiddleware (post-model hook)
    Used for: Cost monitoring, optimization, user billing
    """


# =============================================================================
# INITIALIZATION HELPERS
# =============================================================================


def create_initial_state(
    user_id: str, project_id: str, session_id: str
) -> FullStackAgentState:
    """
    Create initial state with default values.

    Args:
        user_id: User identifier
        project_id: Project identifier
        session_id: Session identifier

    Returns:
        Initialized state ready for agent invocation

    Example:
        >>> state = create_initial_state("user_123", "proj_456", "sess_789")
        >>> state["user_id"]
        'user_123'
        >>> state["current_phase"]
        'planning'
    """
    return {
        # Messages added separately
        "messages": [],
        # Multi-tenant context
        "user_id": user_id,
        "project_id": project_id,
        "session_id": session_id,
        # Workflow tracking
        "current_phase": "planning",
        "next_steps": [],
        "recent_thinking": [],
        # Error handling
        "error_count": 0,
        "last_error": None,
        # Context management
        "conversation_summary": "",
        "iteration_count": 0,
        "last_summarized_at": 0,
        # File/service tracking
        "working_directory": "/workspace",
        "active_files": [],
        "service_pids": {},
        # Token tracking
        "tokens_used": {
            "total_input": 0,
            "total_output": 0,
            "total_cost": 0.0,
            "by_model": {},
            "last_call": {},
        },
    }


def get_state_summary(state: FullStackAgentState) -> dict:
    """
    Get human-readable summary of current state.

    Args:
        state: Current agent state

    Returns:
        Dictionary with formatted state summary

    Example:
        >>> summary = get_state_summary(state)
        >>> print(summary['phase'])
        'backend_dev'
    """
    return {
        "phase": state.get("current_phase", "unknown"),
        "iteration": state.get("iteration_count", 0),
        "errors": state.get("error_count", 0),
        "next_steps": len(state.get("next_steps", [])),
        "recent_thoughts": len(state.get("recent_thinking", [])),
        "active_files": len(state.get("active_files", [])),
        "running_services": len(state.get("service_pids", {})),
        "total_tokens": (
            state.get("tokens_used", {}).get("total_input", 0)
            + state.get("tokens_used", {}).get("total_output", 0)
        ),
        "estimated_cost": f"${state.get('tokens_used', {}).get('total_cost', 0):.4f}",
    }


# Usage Example
# from agent.state import FullStackAgentState, create_initial_state, get_state_summary

# # Create initial state
# state = create_initial_state(
#     user_id="user_123",
#     project_id="proj_456",
#     session_id="sess_789"
# )

# # Add user message
# state["messages"] = [
#     {"role": "user", "content": "Build a todo app"}
# ]

# # Run agent (state gets updated automatically)
# result = await agent.ainvoke(state, context=context)

# # Get summary
# summary = get_state_summary(result)
# print(f"""
# Session Summary:
# - Phase: {summary['phase']}
# - Iterations: {summary['iteration']}
# - Errors: {summary['errors']}
# - Next Steps: {summary['next_steps']}
# - Cost: {summary['estimated_cost']}
# """)
