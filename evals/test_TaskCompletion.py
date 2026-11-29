import os
import sys
sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.evaluate import evaluate
from deepeval.metrics import TaskCompletionMetric
from deepeval.test_case import LLMTestCase
from agents.agent_instrumented import support_agent
from create_chat_model import judge_model

judge = judge_model("gpt-6-luna", temperature=0)

output = support_agent("Where is my order ORD-1042?")

## LLMTestcase are used for blackbox testing like defined input+output
test_case = LLMTestCase(
    input = "Where is my order ORD-1042?",
    actual_output = output
)

evaluate(test_cases = [test_case],
         metrics= [TaskCompletionMetric(threshold=0.7, model = judge)])