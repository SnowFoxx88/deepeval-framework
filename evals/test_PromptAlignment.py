import os
import sys

sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.dataset import EvaluationDataset, Golden
from deepeval.metrics import PromptAlignmentMetric
from deepeval.tracing import observe
from agents.agent_instrumented import support_agent as _support_agent
from create_chat_model import judge_model


judge = judge_model("gpt-6-luna", temperature=0)

@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    return _support_agent( user_input )


prompt_alignment = PromptAlignmentMetric(
    prompt_instructions=[
        "You are a friendly customer-support agent. " 
        # make it fail by adding tool call: "Use the available tools to answer order and refund questions."
        "Keep replies short and helpful."
    ], threshold= 0.7, model = judge
)


dataset = EvaluationDataset(goldens = [

    Golden(input = "Where is my order ORD-1042?"),
    Golden(input="What's the refund policy for electronics?"),
    Golden(input="I want to return order ORD-2099, what should I do?")

])

for golden in dataset.evals_iterator(metrics = [prompt_alignment]):
    support_agent(golden.input)

