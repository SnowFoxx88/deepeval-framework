"""First pytest test: AnswerRelevancy over every support-agent golden.

Run with:
    uv run pytest
    uv run pytest -k answer_relevancy
"""

import pytest

from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase


@pytest.mark.llm
def test_answer_relevancy(support_golden, support_agent, judge, results):
    test_case = LLMTestCase(
        input=support_golden.input,
        actual_output=support_agent(
            support_golden.input,
            expected_output=support_golden.expected_output,
            expected_tools=support_golden.expected_tools,
        ),
    )

    metric = AnswerRelevancyMetric(threshold=0.7, model=judge)
    metric.measure(test_case)

    results.record(test_case, metric)
    assert metric.is_successful(), f"{metric.score} < {metric.threshold}: {metric.reason}"
