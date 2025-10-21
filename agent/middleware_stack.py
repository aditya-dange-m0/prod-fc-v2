"""
Complete middleware stack with built-in and custom middleware.
"""

from langchain.agents.middleware import (
    SummarizationMiddleware,
    ContextEditingMiddleware,
    ModelCallLimitMiddleware,
)
from langchain.agents.middleware.context_editing import ClearToolUsesEdit

from middleware import (
    MetadataExtractorMiddleware,
    phase_aware_prompt,
    TokenTrackerMiddleware,
    IterationTrackerMiddleware,
    UsageMetadataCallbackHandler,
)


def create_middleware_stack():
    """
    Create complete middleware stack for production agent.

    Execution order (important!):
    1. before_model: IterationTracker → Summarization (if needed) → DynamicPrompt
    2. model call happens
    3. after_model: TokenTracker → MetadataExtractor
    4. Context editing (as needed)
    """
    return [
        # =====================================================================
        # TIER 1: ITERATION & LIMITS (Before everything)
        # =====================================================================
        IterationTrackerMiddleware(),
        ModelCallLimitMiddleware(
            run_limit=25,  # Max 25 LLM calls per run
            thread_limit=100,  # Max 100 calls total per thread
            exit_behavior="end",  # Graceful exit
        ),
        # =====================================================================
        # TIER 2: CONTEXT MANAGEMENT (Before model)
        # =====================================================================
        SummarizationMiddleware(
            model="openai:gpt-4o-mini",  # Cheap model for summaries
            max_tokens_before_summary=50000,  # Trigger at 50k tokens
            messages_to_keep=15,  # Keep last 15 messages
            summary_prompt="""Summarize this development session concisely:

**Completed Work:**
- Files created/modified
- Features implemented
- Bugs fixed

**Key Decisions:**
- Architectural choices made
- Tech stack selected

**Current State:**
- What phase are we in?
- What's working?
- What's left to do?

**Next Steps:**
- Immediate actions needed

Be concise but preserve all technical details.
""",
        ),
        # Context editing (clear old tool outputs)
        ContextEditingMiddleware(
            edits=[
                ClearToolUsesEdit(
                    trigger=80000,  # Clear when hitting 80k tokens
                    clear_at_least=20000,  # Free up at least 20k
                    keep=5,  # Keep last 5 tool results
                    exclude_tools=["ask_user"],  # Don't clear user interactions
                    placeholder="[Tool output cleared to save context. Use the tool again if needed.]",
                )
            ]
        ),
        # Dynamic prompts (applied to system prompt)
        phase_aware_prompt,
        # =====================================================================
        # TIER 3: TRACKING (After model)
        # =====================================================================
        TokenTrackerMiddleware(
            log_to_db=False, warn_threshold=50000  # Enable when DB logging is ready
        ),
        MetadataExtractorMiddleware(),
    ]
