"""Shared fixtures for the pytest suite.

The scripts in evals/ stay as they are and are not collected by pytest
(norecursedirs). These tests build the same pieces again, only shaped as
test functions.

Every metric result is collected by the `results` fixture and written to
results/<YYYY-MM-DD>.json when the session ends. One file per day: a second
run on the same day overwrites it.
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
    """Load the shared support-agent goldens.
    Called at import time as the `params=` argument of the `support_golden`
    fixture, so it must not touch a model: only the JSONL file is read.
    Returns:
        The `Golden` objects from data/goldens/support_agent.jsonl.
    """
    dataset = EvaluationDataset()
    dataset.add_goldens_from_jsonl_file(file_path=SUPPORT_AGENT_GOLDENS)
    return dataset.goldens


class Results:
    """Collects one row per metric measurement and writes them to results/."""
    def __init__(self, folder: str = RESULTS_FOLDER):
        """Start an empty collector that will save into `folder`.
        Args:
            folder: directory for the JSON file. Not created until `save()`,
                so a run with nothing recorded pays no file I/O.
        """
        self.folder = folder
        self.rows: list[dict] = []

    def record(self, test_case, metric) -> None:
        """Append one row for a measured metric.
        Call it after `metric.measure()`: `score`, `reason` and
        `is_successful()` are read here, and an unmeasured metric would be
        recorded as a failure with `score = None`.
        Args:
            test_case: the `LLMTestCase` the metric measured.
            metric: the measured metric object.
        Example:
            results.record(test_case, metric)
        """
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
        """Write every recorded row to results/<YYYY-MM-DD>.json.
        The filename is the date, so a second run on the same day replaces the
        first: this is a report, not a history.
        Returns:
            Path of the written file.
        """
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
    """The one `Results` collector every test appends to.

    Session-scoped so rows from all test files land in a single file. Nothing
    is written here; `pytest_sessionfinish` saves at the very end.
    """
    return _results


def pytest_sessionfinish(session, exitstatus):
    """Pytest hook: save the collected rows once, after the last test.

    Does nothing when no row was recorded, so a suite without `@pytest.mark.llm`
    tests never creates `results/`. An exception here would be reported as
    INTERNALERROR (exit code 3) instead of a test failure.

    Args:
        session: the finished session (unused, required by the hook).
        exitstatus: pytest's exit code (unused).
    """
    if _results.rows:
        print(f"\nResults written to {_results.save()}")


@pytest.fixture(scope="session")
def judge():
    """The DeepEval judge shared by every metric in the run.

    Returns:
        An `OpenAIModel` for the `model=` argument of a metric.
    """
    return judge_model("claude-haiku-5-5", temperature=0)


@pytest.fixture(scope="session")
def support_agent():
    """Return the traced agent callable that tests invoke.

    `@observe` wraps the inner `run`, not this fixture: the span has to cover
    the agent call inside the test, not the fixture setup. `run` also copies
    the golden's `expected_output` / `expected_tools` onto the current trace,
    which is where DeepEval reads them from.

    Example:
        reply = support_agent("Where is my order ORD-1042?")
    """

    @observe(name="support_agent")
    def run(user_input: str, expected_output=None, expected_tools=None) -> str:
        """Run the instrumented agent and stamp the golden onto its trace."""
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
    """One golden per test case, straight from the shared JSONL file.

    Parametrized at import time through `_read_goldens()`, so every golden
    becomes its own test id -- the `input` string -- and a failure names the
    question instead of an index.

    Returns:
        A `Golden` with `input`, `expected_output` and `expected_tools`.
    """
    return request.param
