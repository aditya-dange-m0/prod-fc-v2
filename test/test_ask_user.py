# test_ask_user.py
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
# from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
import os

load_dotenv()

@tool
def ask_user(question: str) -> str:
    '''Ask user and wait for response'''
    return interrupt(question)

# Create agent
model = ChatAnthropic(model="claude-sonnet-4-5")
# memory = MemorySaver()

graph = create_react_agent(
    model,
    tools=[ask_user],
    # checkpointer=memory  # Required for interrupt!
)

# # Test it
# config = {"configurable": {"thread_id": "test-123"}}

# # Step 1: Start agent (will interrupt)
# print("Starting agent...\n")
# graph.invoke(
#     {"messages": [("user", "Ask me what my name is")]},
#     config
# )

# # Check state
# state = graph.get_state(config)
# print(f"🛑 Interrupted! Next: {state.next}\n")

# # Step 2: Resume with answer
# print("Resuming with user input...\n")
# result = graph.invoke(
#     Command(resume="My name is Alice"),
#     config
# )

# print(f"✅ Final: {result['messages'][-1].content}")

# def test_openrouter():
#     print("Testing OpenRouter...")
#     model = ChatOpenAI(
#         model="anthropic/claude-sonnet-4-5",
#         base_url="https://openrouter.ai/api/v1",
#         api_key=os.getenv("OPENROUTER_API_KEY"),
#         max_tokens=18024
#     )
#     response = model.invoke("Say 'OpenRouter working!'")
#     print(f"✅ OpenRouter: {response.content}")