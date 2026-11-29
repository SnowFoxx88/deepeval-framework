"""Shared tool library plus the MCP tool server.

Agents import the registry API from here:

    from tools import execute_tool, list_tools, openai_tools, select_tools

`tools/mcp_server.py` is not part of the registry - it is a standalone process that
serves `get_shipping_options` over stdio.
"""

from tools.shop import TOOLS
from tools.registry import execute_tool, list_tools, openai_tools, select_tools

__all__ = [
    "TOOLS",
    "execute_tool",
    "list_tools",
    "openai_tools",
    "select_tools",
]
