"""
agent_instrumented.py
=====================
SAME agent as agent_plain.py, with DeepEval observability added.

What changed vs agent_plain.py? Only 4 things — all marked with "NEW":

  (1) Import CallbackHandler from deepeval.integrations.langchain
  (2) Build the callback handler once (no metrics baked in — metrics are
      attached by the test file at run time)
  (3) Pass it via config={"callbacks": [...]} on .invoke()
  (4) (Optional) Add @observe on the outer Python wrapper so any
      non-LangChain code we add later (guardrails, post-processing)
      also shows up as spans

That's it. Four lines, and now QA can run component-level evals
without ever touching this file again.
"""

import asyncio
from pathlib import Path

import nest_asyncio
nest_asyncio.apply()

from dotenv import load_dotenv
from create_chat_model import chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()
from tools import select_tools
from langchain.agents import create_agent

# --- (1) NEW: import DeepEval tracing primitives --------------------------
from deepeval.integrations.langchain import CallbackHandler
from deepeval.tracing.context import update_current_trace

# ---------------------------------------------------------------------------
# Define llm.
# ---------------------------------------------------------------------------
LLM_MODEL = "deepseek-v4.1-flash"

# ---------------------------------------------------------------------------
# Same agent as agent_plain.py. The order/refund tools come from the tools/ library.
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are a friendly customer-support agent. "
    "Use the available tools to answer order and refund questions. "
    "Keep replies short and helpful."
)

# Load one extra tool from the MCP server at startup and merge it in.
_mcp_tools = asyncio.run(
    MultiServerMCPClient({
        "shopease": {
            "command": "python",
            "args": [str(Path(__file__).resolve().parents[1] / "tools" / "mcp_server.py")],
            "transport": "stdio",
        }
    }).get_tools()
)


def build_agent(tool_names: list[str] | None = None):
    """Build the agent with a restricted toolbox (None = every tool).

    This only changes which tools are available; the model still decides which of
    them to call. The MCP tool from tools/mcp_server.py is always added on top.
    """
    return create_agent(
        model=chat_model(model=LLM_MODEL, temperature=0),
        tools=select_tools(tool_names) + _mcp_tools,
        system_prompt=SYSTEM_PROMPT,
    )


_default_agent = build_agent()


# --- (2) NEW: a single shared callback handler ----------------------------
# This handler captures every LangChain LLM call, tool call, and chain step
# as a DeepEval span automatically. No per-function decoration needed for
# anything LangChain owns.
deepeval_callback = CallbackHandler()


def support_agent(user_input: str, tool_names: list[str] | None = None) -> str:
    """Run the agent on a user message and return the final reply.

    tool_names: restricts which tools the agent may use, e.g. ["get_order_status"].
    None (the default) exposes every tool in the tools/ library, plus the MCP tool.
    """
    agent = _default_agent if tool_names is None else build_agent(tool_names)
    # --- (3) NEW: pass the callback handler in the .invoke() config ------
    result = asyncio.run(agent.ainvoke(
        {"messages": [{"role": "user", "content": user_input}]},
        config={"callbacks": [deepeval_callback]},
    ))
    reply = result["messages"][-1].content
    update_current_trace(output=reply)
    return reply


if __name__ == "__main__":
    print(support_agent("Where is my order ORD-1042?"))
