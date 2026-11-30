"""LLM access for the demo.

The only place that reads OPENAI_BASE_URL / OPENAI_API_KEY and builds clients:

    from llm import chat_model, judge_model
"""

from llm.models import SESSION_ID, chat_model, judge_model

__all__ = ["SESSION_ID", "chat_model", "judge_model"]
