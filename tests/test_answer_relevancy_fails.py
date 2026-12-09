"""AnswerRelevancy, deliberately failing: the answer ignores the question.

Observe: score below THRESHOLD, and metric.reason (with pytest -s).
Knob:    actual_output -- make it answer the question and this test goes red.
Proves:  a fluent, on-brand answer can still be irrelevant.
"""

import pytest

from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase

THRESHOLD = 0.7


@pytest.mark.llm
def test_answer_relevancy_rejects_off_topic_answer(judge, results):
    test_case = LLMTestCase(
        input="Where is my order ORD-1042?",
        actual_output=(
            "Our refund policy allows returns within 30 days of delivery. "
            "Just send the item back in its original packaging."
        ),
    )

    metric = AnswerRelevancyMetric(threshold=THRESHOLD, model=judge)
    metric.measure(test_case)
    results.record(test_case, metric)

    # Read this with `pytest -s`: on a green run nothing else is shown, and the
    # reason is the whole lesson.
    print(f"\nreason: {metric.reason}")

    assert not metric.is_successful()
    # A margin, not just "under the threshold": a 0.69 would also satisfy
    # `is_successful() == False` while teaching the wrong lesson.
    assert metric.score < 0.5, f"expected a clear miss, got {metric.score}"
