"""
agent_plain.py
==============
A simple customer-support agent built with LangChain + DeepSeek.
The tools live in the tools/ library:
  - get_order_status(order_id)  -> shipping info
  - get_refund_policy(category) -> refund rules
It uses DeepSeek to decide which tool to call and to compose the answer.
"""

from dotenv import load_dotenv
from llm import chat_model
import confident_trace
from langchain.agents import create_agent
from tools import select_tools

load_dotenv()
confident_trace.init()
LLM_MODEL = "deepseek-v4.1-flash"


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are a friendly customer-support agent. "
    "Use the available tools to answer order and refund questions. "
    "Keep replies short and helpful."
)


# ---------------------------------------------------------------------------
# The agent — a LangGraph agent powered by deepseek.
# ---------------------------------------------------------------------------
agent = create_agent(
    model=chat_model(LLM_MODEL, 0),
    tools=select_tools(),
    system_prompt=SYSTEM_PROMPT,
)


# ---------------------------------------------------------------------------
# Single entry point — this is what test code will import.
# ---------------------------------------------------------------------------
@confident_trace.span(type="agent", name="support_agent")
def support_agent(user_input: str) -> str:
    """Run the agent on a user message and return the final reply."""
    result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
    return result["messages"][-1].content


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print(support_agent("Where is my order ORD-1042?"))
    confident_trace.flush()
