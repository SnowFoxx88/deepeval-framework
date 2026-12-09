"""Shared fixtures for the pytest suite.

The scripts in evals/ stay as they are and are not collected by pytest
(norecursedirs). These tests build the same pieces again, only shaped as
test functions.

Every metric result is collected by the `results` fixture and written to
results/<timestamp>.json (plus results) when the session ends.
"""

import json
import os
from datetime import datetime

import pytest

from deepeval.dataset import EvaluationDataset
from deepeval.tracing import observe, update_current_trace
from llm import judge_model
from agents.agent_instrumented import support_agent as _support_agent

# ---------------------------------------------------------------------------
# Set global paths
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPPORT_AGENT_GOLDENS = os.path.join(REPO_ROOT, "data", "goldens", "support_agent.jsonl")
RESULTS_FOLDER = os.path.join(REPO_ROOT, "results")


def _read_goldens():
    """Read the goldens without calling any model (safe at collection time)."""
    dataset = EvaluationDataset()
    dataset.add_goldens_from_jsonl_file(file_path=SUPPORT_AGENT_GOLDENS)
    return dataset.goldens


class Results:
    """Collects one row per metric measurement and writes them to results/."""

    def __init__(self, folder: str = RESULTS_FOLDER):
        self.folder = folder
        self.rows: list[dict] = []

    def record(self, test_case, metric) -> None:
        self.rows.append(
            {
                "test": os.environ.get("PYTEST_CURRENT_TEST", "").split(" (")[0],
                "input": test_case.input,
                "actual_output": test_case.actual_output,
                "metric": metric.__class__.__name__,
                "threshold": getattr(metric, "threshold", None),
                "score": getattr(metric, "score", None),
                "passed": metric.is_successful(),
                "reason": getattr(metric, "reason", None),
            }
        )

    def save(self) -> str:
        os.makedirs(self.folder, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d")
        path = os.path.join(self.folder, f"{stamp}.json")
        text = json.dumps(self.rows, indent=2, ensure_ascii=False)

        with open(path, "w", encoding="utf-8") as file:
            file.write(text)

        return path


_results = Results()


@pytest.fixture(scope="session")
def results():
    """Session-wide result collector; written by pytest_sessionfinish."""
    return _results


def pytest_sessionfinish(session, exitstatus):
    if _results.rows:
        print(f"\nResults written to {_results.save()}")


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
