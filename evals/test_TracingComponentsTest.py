import sys, os

sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset
from deepeval.metrics import TaskCompletionMetric, ToolCorrectnessMetric
from deepeval.tracing import observe, update_current_trace
from agents.agent_instrumented import support_agent as _support_agent
from llm import judge_model


judge = judge_model("claude-haiku-5-5", temperature=0)

#Trace have expected values and actual values
@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    golden = get_current_golden()
    if golden:
        if golden.expected_tools:
            update_current_trace(expected_tools=golden.expected_tools)
        if golden.expected_output:
            update_current_trace(expected_output=golden.expected_output)

    return _support_agent(user_input)


# define metrics
task_completion = TaskCompletionMetric(threshold=0.7, model=judge)
tool_correctness = ToolCorrectnessMetric() # no llm needed, just toolcall=yes/no

GOLDENS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "goldens", "support_agent.jsonl")

data_set = EvaluationDataset()
data_set.add_goldens_from_jsonl_file(file_path=GOLDENS_FILE)


for golden in data_set.evals_iterator(metrics =[task_completion, tool_correctness]):
    support_agent(golden.input)

