"""Shop support tools: orders and refunds.

One module for both related areas, so the demo's tool list stays in one place.

A tool is a plain Python function: type hints in, string out. The docstring is what the
LLM reads to decide when to call it. Add the function to TOOLS at the bottom.
"""

# ---------------------------------------------------------------------------
# Fake data (keeps the demo offline and deterministic)
# ---------------------------------------------------------------------------
ORDERS = {
    "ORD-1042": {"status": "Shipped",    "eta": "2026-05-13"},
    "ORD-2099": {"status": "Delivered",  "eta": "2026-05-08"},
    "ORD-7777": {"status": "Processing", "eta": "2026-05-15"},
}

REFUND_POLICIES = {
    "electronics": "Electronics can be returned within 15 days, unopened.",
    "clothing":    "Clothing can be returned within 30 days with tags attached.",
    "food":        "Food items are non-returnable for safety reasons.",
    "furniture":   "Furniture can be returned within 30 days if unassembled.",
}


# ---------------------------------------------------------------------------
# Order tools
# ---------------------------------------------------------------------------
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its ID."""
    order = ORDERS.get(order_id.upper())
    if not order:
        return f"No order found with ID {order_id}."
    return f"Order {order_id.upper()} is {order['status']}. ETA: {order['eta']}."


# ---------------------------------------------------------------------------
# Refund tools
# ---------------------------------------------------------------------------
def get_refund_policy(category: str) -> str:
    """Return the refund policy for a product category."""
    policy = REFUND_POLICIES.get(category.lower())
    if not policy:
        return f"No refund policy on file for '{category}'."
    return policy


# ---------------------------------------------------------------------------
# Tool list — add every new tool here once.
# ---------------------------------------------------------------------------
TOOLS = [
    get_order_status,
    get_refund_policy,
]
