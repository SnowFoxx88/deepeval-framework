"""Shared fixtures for the pytest suite.

The scripts in evals/ stay as they are and are not collected by pytest
(norecursedirs). These tests build the same pieces again, only shaped as
test functions.
"""

import os
import pytest

from deepeval.dataset import EvaluationDataset
from deepeval.tracing import observe, update_current_trace
from llm import judge_model
from agents.agent_instrumented import support_agent as _support_agent

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPPORT_AGENT_GOLDENS = os.path.join(REPO_ROOT, "data", "goldens", "support_agent.jsonl")


def _read_goldens():
    """Read the goldens without calling any model (safe at collection time)."""
    dataset = EvaluationDataset()
    dataset.add_goldens_from_jsonl_file(file_path=SUPPORT_AGENT_GOLDENS)
    return dataset.goldens


@pytest.fixture(scope="session")
def judge():
    """One judge model for the whole run."""
    return judge_model("claude-haiku-5-5", temperature=0)


@pytest.fixture(scope="session")
def support_agent():
    """The instrumented agent, traced, with expected values copied onto the trace."""

    @observe(name="support_agent")
    def run(user_input: str, expected_output=None, expected_tools=None) -> str:
        if expected_output is not None or expected_tools is not None:
            update_current_trace(
                expected_output=expected_output,
                expected_tools=expected_tools,
            )
        return _support_agent(user_input)

    return run


@pytest.fixture(
    scope="session",
    params=_read_goldens(),
    ids=lambda golden: golden.input,
)

def support_golden(request):
    """One golden per test case, straight from the shared JSONL file."""
    return request.param
