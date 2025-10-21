"""
Dynamic Prompt Middleware - Phase-aware system prompts.

Runs: Automatically via @dynamic_prompt decorator
Purpose: Inject phase-specific instructions into system prompt
"""

import logging
from langchain.agents.middleware import dynamic_prompt, ModelRequest
from langgraph.runtime import Runtime
from context.runtime_context import RuntimeContext

logger = logging.getLogger(__name__)

# Phase-specific instruction templates
PHASE_INSTRUCTIONS = {
    "planning": """
**PLANNING PHASE**

Focus:
- Ask clarifying questions about requirements
- Propose tech stack and architecture
- Break down project into clear phases
- Identify potential challenges

Actions:
- Use ask_user tool for clarification
- Use web_search to find best practices
- Think through architectural decisions
""",
    
    "backend_dev": """
**BACKEND DEVELOPMENT PHASE**

Focus:
- Build APIs with proper error handling
- Design database models with relationships
- Implement authentication/authorization
- Write clean, production-ready code

Best Practices:
- Use absolute imports
- Add type hints
- Handle edge cases
- Log important events
- Test endpoints as you build
""",
    
    "frontend_dev": """
**FRONTEND DEVELOPMENT PHASE**

Focus:
- Build responsive UI components
- Implement state management
- Integrate with backend APIs
- Handle loading/error states

Best Practices:
- Component composition
- Proper error boundaries
- Accessibility (a11y)
- Mobile-friendly design
""",
    
    "testing": """
**TESTING PHASE**

Focus:
- Write comprehensive tests
- Test happy paths and edge cases
- Debug failing tests systematically
- Fix bugs without breaking other features

Approach:
- Unit tests for business logic
- Integration tests for APIs
- E2E tests for critical flows
- Use debugging tools effectively
""",
    
    "integration": """
**INTEGRATION/DEPLOYMENT PHASE**

Focus:
- Connect frontend and backend
- Configure environment variables
- Setup Docker/deployment
- Ensure production readiness

Checklist:
- CORS configuration
- Environment variables
- Database migrations
- Health check endpoints
- Error monitoring
"""
}

@dynamic_prompt
def phase_aware_prompt(request: ModelRequest) -> str:
    """
    Generate phase-aware system prompt.
    
    Injects additional instructions based on current phase in state.
    """
    # Get current state
    state = request.state
    current_phase = state.get('current_phase', 'planning')
    
    # Base prompt (always included)
    base_prompt = """You are an expert Full-Stack Development Agent.

IMPORTANT: Always start responses with metadata block (see examples in main prompt).
"""
    
    # Add phase-specific instructions
    phase_instructions = PHASE_INSTRUCTIONS.get(current_phase, "")
    
    # Add recent thinking for continuity
    recent_thinking = state.get('recent_thinking', [])
    if recent_thinking:
        last_thought = recent_thinking[-1]
        context_reminder = f"""
**CONTINUITY**: Last thought: "{last_thought['thinking']}"
Remember what you were working on and continue from there.
"""
        base_prompt += context_reminder
    
    # Add error context if present
    error_count = state.get('error_count', 0)
    if error_count > 0:
        last_error = state.get('last_error')
        if last_error:
            error_reminder = f"""
⚠️ **RECENT ERROR** (Count: {error_count}): {last_error['description']}
Be careful to avoid similar errors.
"""
            base_prompt += error_reminder
    
    # Combine
    full_prompt = base_prompt + phase_instructions
    
    logger.debug(f"📝 Generated prompt for phase: {current_phase}")
    
    return full_prompt
