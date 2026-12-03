import os
import sys


sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.dataset import EvaluationDataset
from deepeval.metrics import PromptAlignmentMetric, StepEfficiencyMetric, AnswerRelevancyMetric
from deepeval.tracing import observe
from agents.agent_instrumented import support_agent as _support_agent
from llm import judge_model


judge = judge_model("claude-haiku-5-5", temperature=0)


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    return _support_agent( user_input )

answer_relevancy = AnswerRelevancyMetric(threshold = 0.7, model = judge)
step_efficiency = StepEfficiencyMetric(threshold=0.5,model = judge)

prompt_alignment = PromptAlignmentMetric(
    prompt_instructions=[
        "You are a friendly customer-support agent. " 
        # make it fail by adding tool call: Use the available tools to answer order and refund questions.
        "Keep replies short and helpful."
    ], threshold= 0.7, model = judge
)


GOLDENS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "goldens", "support_agent.jsonl")

dataset = EvaluationDataset()
dataset.add_goldens_from_jsonl_file(file_path=GOLDENS_FILE)

for golden in dataset.evals_iterator(metrics = [prompt_alignment,step_efficiency,answer_relevancy]):
    support_agent(golden.input)
