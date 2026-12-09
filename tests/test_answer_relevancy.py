"""AnswerRelevancy: does the answer address the question?

Observe: score against THRESHOLD, and metric.reason when a golden misses.
Knob:    THRESHOLD -- 0.5 is permissive, 0.99 is strict; watch which goldens flip.
Proves:  relevance is graded, not pass/fail; the threshold picks the line.
"""

import pytest

from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase

THRESHOLD = 0.7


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

    metric = AnswerRelevancyMetric(threshold=THRESHOLD, model=judge)
    metric.measure(test_case)

    results.record(test_case, metric)
    assert metric.is_successful()
