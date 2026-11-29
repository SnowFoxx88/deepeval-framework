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
from create_chat_model import chat_model

load_dotenv()

import confident_trace

confident_trace.init()

from langchain.agents import create_agent
from tools import select_tools

LLM_MODEL = "deepseek-v4.1-flash"

SYSTEM_PROMPT = (
    "You are a friendly customer-support agent. "
    "Use the available tools to answer order and refund questions. "
    "Keep replies short and helpful."
)


# ---------------------------------------------------------------------------
# The agent — a LangGraph agent powered by deepseek.
# ---------------------------------------------------------------------------
def build_agent(tool_names: list[str] | None = None):
    """Build the agent with a restricted toolbox (None = every tool).

    This only changes which tools are available; the model still decides which of
    them to call.
    """
    return create_agent(
        model=chat_model(LLM_MODEL, 0),
        tools=select_tools(tool_names),
        system_prompt=SYSTEM_PROMPT,
    )


_default_agent = build_agent()


# ---------------------------------------------------------------------------
# Single entry point — this is what test code will import.
# ---------------------------------------------------------------------------
@confident_trace.span(type="agent", name="support_agent")
def support_agent(user_input: str, tool_names: list[str] | None = None) -> str:
    """Run the agent on a user message and return the final reply.

    tool_names: restricts which tools the agent may use, e.g.
    ["get_order_status"]. It does not pick a tool - the model still chooses which
    one to call. None (the default) exposes every tool in the tools/ library.
    """
    agent = _default_agent if tool_names is None else build_agent(tool_names)
    result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
    return result["messages"][-1].content


if __name__ == "__main__":
    print(support_agent("Where is my order ORD-1042?"))
    confident_trace.flush()
