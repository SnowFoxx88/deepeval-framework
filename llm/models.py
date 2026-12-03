"""Model factories for the demo.

Both factories talk to the same OpenAI-compatible endpoint (`OPENAI_BASE_URL`) with the
same key. The difference is the framework they belong to:

    chat_model()  -> LangChain  (ChatOpenAI)   used by the agents
    judge_model() -> DeepEval   (OpenAIModel)  used by the metrics as judge
"""

import os
from dotenv import load_dotenv
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from deepeval.models import OpenAIModel

load_dotenv()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SESSION_ID = "deepeval-agent-demo"

if not OPENAI_BASE_URL or not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_BASE_URL und OPENAI_API_KEY needs to be defined.")

def chat_model(model: str, temperature: float = 0) -> BaseChatModel:
    """Build the LangChain model used by the agents.
    Args:
        model: chat model name, e.g. "deepseek-v4.1-flash".
        temperature: 0 keeps the agent deterministic; raise it to vary the answers.

    Example:
        chat = chat_model("deepseek-v4.1-flash", temperature=0)
    """
    return ChatOpenAI(
        base_url=OPENAI_BASE_URL,
        model=model,
        api_key=OPENAI_API_KEY,
        temperature=temperature,
        default_headers={"x-opencode-session": SESSION_ID},
    )

def judge_model(model: str, temperature: float = 0) -> OpenAIModel:
    """Build the DeepEval judge model used by the metrics. Do not pass it to `create_agent()`: that expects a LangChain `BaseChatModel`.

    Args:
        model: judge model name, e.g. "claude-haiku-5-5".
        temperature: 0 keeps scoring reproducible; a judge should not be creative.

    Example:
        judge = judge_model("claude-haiku-5-5", temperature=0)
    """
    return OpenAIModel(
        model=model,
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_BASE_URL,
        temperature=temperature,
        default_headers={"x-opencode-session": SESSION_ID},
    )
