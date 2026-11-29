import os
import sys


sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.dataset import EvaluationDataset, Golden
from deepeval.metrics import PromptAlignmentMetric, StepEfficiencyMetric, AnswerRelevancyMetric
from deepeval.tracing import observe
from agents.agent_instrumented import support_agent as _support_agent
from llm import judge_model

judge = judge_model("gpt-6-luna", temperature=0)


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    return _support_agent( user_input )

answer_relevancy = AnswerRelevancyMetric(threshold = 0.7, model = judge)

dataset = EvaluationDataset(goldens = [
    Golden(input = "Where is my order ORD-1042?"),

])

for golden in dataset.evals_iterator(metrics = [answer_relevancy]):
    support_agent(golden.input)
