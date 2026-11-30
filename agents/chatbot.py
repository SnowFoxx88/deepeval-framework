"""
chatbot.py
==========
A multi-turn customer-support chatbot with tool calling, built with gpt-6-luna.

Tools available (tools/shop.py):
  - get_order_status(order_id)   → real-time shipping status from in-memory DB
  - get_refund_policy(category)  → refund rules per product category

Unlike agent_plain.py (which delegates the tool-call loop to LangGraph),
this chatbot manages the loop manually so the full message history — including
tool calls and tool results — is preserved across turns. This is what makes
multi-turn evaluation possible with DeepEval.

chat() returns:
  - reply        : the final assistant text shown to the user
  - history      : updated message history to pass into the next turn
  - tools_called : list of (tool_name, args, result) for this turn

Usage:
    history = []
    reply, history, tools = chat("Where is order ORD-1042?", history)
    reply, history, tools = chat("What about the refund policy?", history)

How to run standalone:
    python -m agents.chatbot
"""

from dotenv import load_dotenv

load_dotenv()

import json
from openai import OpenAI
from tools import execute_tool, openai_tools
from llm import SESSION_ID

# `OpenAI()` also reads OPENAI_BASE_URL from the environment, so this client
# talks to the same OpenAI-compatible endpoint as the other agents. The
# x-opencode-session header is mandatory: the endpoint rejects requests
# without it with HTTP 400.
client = OpenAI(default_headers={"x-opencode-session": SESSION_ID})
LLM_MODEL = "gpt-6-luna"

# Tool definitions come from the tools/ library, formatted for the OpenAI API.
OPENAI_TOOLS = openai_tools()

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a friendly and professional customer-support chatbot \
for ShopEasy, an online retail store.

You have access to two tools:
  - get_order_status : use whenever a customer asks about a specific order
  - get_refund_policy: use whenever a customer asks about returns or refunds

Rules:
- Always use the tools when you have the information needed to call them.
- Be concise and polite.
- Never discuss topics outside of ShopEasy customer support.
- Remember everything the customer tells you in the current conversation."""


# ---------------------------------------------------------------------------
# chat() — one user turn, returns reply + updated history + tools used
# ---------------------------------------------------------------------------
def chat(user_message: str, history: list[dict], tool_names: list[str] | None = None) -> tuple[str, list[dict], list[dict]]:
    """
    Send one user message, handle any tool calls, return the final reply.

    tool_names: restricts which tools the model may call, e.g.
    ["get_refund_policy"]. It does not pick a tool - the model still decides which
    one fits the message. None (the default) exposes every tool in the tools/
    library.

    Returns:
        reply        : final assistant text
        history      : updated message list (include in next call)
        tools_called : list of {"name": ..., "args": ..., "result": ...}
                       for all tools the model called this turn
    """
    tools = OPENAI_TOOLS if tool_names is None else openai_tools(tool_names)
    history = history + [{"role": "user", "content": user_message}]
    tools_called = []

    while True:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
            tools=tools,
            tool_choice="auto",
            temperature=0,
        )

        msg = response.choices[0].message

        # No tool call — final answer
        if not msg.tool_calls:
            reply = msg.content
            history = history + [{"role": "assistant", "content": reply}]
            return reply, history, tools_called

        # Execute every tool the model requested, then loop back
        history = history + [msg]          # append the assistant's tool-call message
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            result = execute_tool(tc.function.name, args)
            tools_called.append({
                "name":   tc.function.name,
                "args":   args,
                "result": result,
            })
            history = history + [{
                "role":         "tool",
                "tool_call_id": tc.id,
                "content":      result,
            }]


# ---------------------------------------------------------------------------
# Standalone interactive demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("ShopEasy Support Chatbot (with tools) — type 'quit' to exit\n")
    history = []
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit"):
            break
        reply, history, tools = chat(user_input, history)
        if tools:
            for t in tools:
                print(f"  [tool] {t['name']}({t['args']}) → {t['result']}")
        print(f"Bot: {reply}\n")
