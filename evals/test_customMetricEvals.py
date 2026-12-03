#Assertion - Judge LLM (Expected output) -> Actual output
import sys, os

sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset
from deepeval.metrics import GEval
from deepeval.test_case import SingleTurnParams
from deepeval.tracing import observe, update_current_trace
from agents.agent_instrumented import support_agent as _support_agent
from llm import judge_model

judge = judge_model("claude-haiku-5-5", temperature=0)

@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    golden = get_current_golden()
    if golden:
        if golden.expected_output:
            update_current_trace( expected_output=golden.expected_output )

    return _support_agent( user_input )


correctness = GEval(
    name = "Correctness",
    criteria=(
        "Determine whether the actual output conveys the same factual information "
        "as the expected output. Minor wording differences are acceptable; "
        "missing or wrong facts are not."
    ),
    model=judge,
    threshold=0.80,
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.EXPECTED_OUTPUT,
        SingleTurnParams.ACTUAL_OUTPUT
    ]
)


GOLDENS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "goldens", "support_agent.jsonl")

dataset = EvaluationDataset()
dataset.add_goldens_from_jsonl_file(file_path=GOLDENS_FILE)

for golden in dataset.evals_iterator(metrics=[correctness]):
    support_agent(golden.input)

















