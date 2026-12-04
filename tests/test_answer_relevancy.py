"""First pytest test: AnswerRelevancy over every support-agent golden.

Run with:
    uv run pytest
    uv run pytest -k answer_relevancy
"""

import pytest

from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase


@pytest.mark.llm
def test_answer_relevancy(support_golden, support_agent, judge):
    test_case = LLMTestCase(
        input=support_golden.input,
        actual_output=support_agent(
            support_golden.input,
            expected_output=support_golden.expected_output,
            expected_tools=support_golden.expected_tools,
        ),
    )
    assert_test(test_case, [AnswerRelevancyMetric(threshold=0.7, model=judge)])
