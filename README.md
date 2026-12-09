# DeepEval Agentic Testing Demo

A small teaching repo that shows how to evaluate LLM agents with DeepEval: from a plain
tool-calling agent to traced component evaluation, RAG metrics, multi-turn conversation
metrics, synthetic goldens and safety checks.

Four agent variants, eleven eval scripts, one message: **the agent barely has to change —
the evaluation does the work.**

## Two homes, on purpose

| Folder | Role | Rules |
|---|---|---|
| `tests/` | **The suite.** pytest, collected, CI. | The maintained version. Assertions decide pass/fail. |
| `evals/` | **The playground.** Standalone scripts + Confident AI demos. | Run one at a time. Copy-paste friendly. Not required to stay in sync. |

Why both: a script is the better teaching artefact (top-to-bottom, no fixtures, one concept per
file), a pytest suite is the better engineering artefact (selectable, assertable, reportable).
Showing both, and naming which is which, is part of the lesson.

Rule of thumb: **new lessons go to `tests/`.** `evals/` only changes when a demo needs it.
Nothing in `evals/` is ever collected: the files are `eval_*.py`, not `test_*.py`.

---

## What's in here

| File | What it is |
|---|---|
| `agents/agent_plain.py` | A LangChain customer-support agent with two tools (`get_order_status`, `get_refund_policy`). Confident tracing only, **no DeepEval code**. The "before" state. |
| `agents/agent_instrumented.py` | The same agent with DeepEval instrumentation added, plus one extra tool served over MCP (`tools/mcp_server.py`). |
| `agents/rag_agent.py` | Retrieval-augmented agent: 9 policy documents in an in-memory vector store, one `search_policies` tool, retrieved chunks forwarded as `retrieval_context`. |
| `agents/chatbot.py` | Multi-turn support chatbot on the raw OpenAI SDK (no LangChain). Manages the tool loop itself so history survives across turns. |
| `llm/models.py` | `chat_model()` for the agents, `judge_model()` for the DeepEval judge. |
| `tools/shop.py` | Order and refund tools in one file: `ORDERS` and `REFUND_POLICIES` loaded from `data/shop_testdata.json`, both functions, and the `TOOLS` list. Plain Python. |
| `tools/registry.py` | Derives LangChain tools and OpenAI schemas from those functions; provides `list`/`select`/`execute`. |
| `tools/mcp_server.py` | FastMCP server exposing `get_shipping_options`. Spawned as a stdio subprocess by `agents/agent_instrumented.py`. |
| `demo_call.py` | One-shot smoke test for the model wrapper. |
| `data/policies.txt` | Source document used by the Synthesizer eval. |
| `data/shop_testdata.json` | Orders and refund policies loaded by `tools/shop.py`. |
| `data/goldens/support_agent.jsonl` | Goldens for the support-agent evals, one JSON object per line. |
| `evals/` | The eleven evaluation scripts (below) + `INTRO_WHY_AI_EVALS.md`, a longer course text. |
| `tests/` | The pytest suite: `conftest.py` (fixtures, goldens, `Results` collector) and `test_answer_relevancy.py`. Results are written to `results/<date>.json`. |

### The playground scripts (`evals/`)

These run top to bottom, one concept per file, and are meant to be read as much as run. They are
also where the Confident AI demos live: tracing uploads (`eval_tracing_components.py`), synthesized
goldens (`eval_agent_synthesized.py`), red teaming (`eval_red_team_security.py`).

| Script | What it teaches | Metrics |
|---|---|---|
| `eval_task_completion.py` | Black-box eval of one input/output pair | Task Completion |
| `eval_tracing_components.py` | Component-level eval on a traced run | Task Completion, Tool Correctness |
| `eval_answer_relevancy.py` | One metric, goldens from a JSONL file | Answer Relevancy |
| `eval_prompt_alignment.py` | Instructions in, verdict out | Prompt Alignment |
| `eval_step_efficiency.py` | Was the trace efficient? | Step Efficiency |
| `eval_multiple_metrics.py` | Three metrics on the same goldens at once | Answer Relevancy, Step Efficiency, Prompt Alignment |
| `eval_custom_metric.py` | Custom criterion against an expected answer | GEval "Correctness" |
| `eval_rag_agent.py` | Retrieval quality vs. answer quality | Contextual Precision, Contextual Recall, Answer Relevancy, Faithfulness |
| `eval_chatbot_combined.py` | Multi-turn conversation evaluation, one shared conversation | Turn Relevancy, Knowledge Retention, Conversation Completeness, ConversationalGEval "Correctness" |
| `eval_agent_synthesized.py` | Auto-generated goldens + safety | Bias, Toxicity, PII Leakage |
| `eval_red_team_security.py` | Generated attacks against the agent | PII Leakage, Prompt Leakage |

---

## Setup

Dependencies are managed with [uv](https://docs.astral.sh/uv/) — no pip, no manual
virtualenv activation. `uv run` always uses the project's `.venv` (Python 3.12, pinned in
`.python-version`).

```bash
# 1. Install dependencies (creates .venv, installs exactly what uv.lock pins,
#    and installs this repo itself in editable mode so agents/, llm/ and tools/
#    import from anywhere)
uv sync

# 2. Create a .env file (gitignored) with your credentials:
#      OPENAI_API_KEY=sk-...
#      OPENAI_BASE_URL=https://...   # OpenAI-compatible endpoint
#      CONFIDENT_API_KEY=...         # optional: traces in the Confident AI UI
```

`llm/models.py` fails fast if `OPENAI_API_KEY` or `OPENAI_BASE_URL` is missing.
All LangChain agents and `agents/chatbot.py` run on `deepseek-v4.1-flash`; the evals judge
with `claude-haiku-5-5`.

---

## Run it

```bash
# sanity checks (agents live in agents/, so run them as modules)
uv run python -m agents.agent_plain
uv run python -m agents.agent_instrumented
uv run python -m agents.rag_agent
uv run python -m agents.chatbot            # interactive; 'quit' to exit

# one eval at a time
uv run python evals/eval_tracing_components.py
uv run python evals/eval_rag_agent.py
uv run python evals/eval_chatbot_combined.py
```

`uv sync` also installs this repo itself in editable mode (`deepeval-agent-demo`), so `agents/`,
`llm/` and `tools/` import from anywhere. The `-m` form below still works and stays the documented
one; `uv run python agents/agent_plain.py` now works too, because the package no longer depends on
the current directory being importable.

Run commands from the repo root anyway — that is where `.env` lives and where `tools/shop.py`
finds `data/shop_testdata.json` relative to its own file.

The files in `evals/` are **scripts, not pytest tests** — they run at import time.
`pytest evals/` would start every evaluation at once (and every API call with it).
Each run writes its last result to `.deepeval/` in the current working directory.

---

## The teaching point

Diff `agents/agent_plain.py` against `agents/agent_instrumented.py`: the agent logic is
unchanged. Only four things were added:

1. `from deepeval.integrations.langchain import CallbackHandler`
2. `deepeval_callback = CallbackHandler()`
3. `config={"callbacks": [deepeval_callback]}` on `.invoke()`
4. `update_current_trace(output=reply)` in the wrapper

That's the whole ask QA makes of a developer. Everything else happens in the test file:
goldens, metrics, thresholds.

The eval files add a thin `@observe`-wrapped twin of the agent function. Its only job is to
copy the current golden's `expected_output` / `expected_tools` onto the trace
(`get_current_golden()` → `update_current_trace(...)`), because DeepEval reads those from the
trace, not from the golden. In `eval_rag_agent.py`, `retrieval_context` comes from
`agents/rag_agent.py` itself instead.

---

## The tool library

`tools/shop.py` collects the order and refund tools – data, plain functions and the `TOOLS` list
in one file. `tools/registry.py` derives the LangChain and OpenAI views from them. No agent defines
a tool itself:

```python
from tools import execute_tool, list_tools, openai_tools, select_tools

list_tools()                                        # ["get_order_status", "get_refund_policy"]
select_tools()                                      # LangChain tools (agent_plain, agent_instrumented)
openai_tools()                                      # OpenAI function definitions (chatbot)
execute_tool("get_order_status", {"order_id": "ORD-1042"})
```

`agent_plain.py` and `agent_instrumented.py` each build their single agent at import
(`agent = create_agent(...)`) and expose only `support_agent(user_input)`. A smaller toolbox there
means editing the module; passing `tool_names=` raises `TypeError`.

Adding a function to `tools/shop.py` and the `TOOLS` list makes it available to all three agents
at once – in both formats, without touching an agent file.

---

## Suggested lesson flow

| Minute | Activity |
|---|---|
| 0-5 | Show `agents/agent_plain.py`. Ask: "How would you test this?" |
| 5-10 | Show `agents/agent_instrumented.py` side-by-side. Walk through the 4-line diff. |
| 10–25 | Walk through `evals/eval_tracing_components.py` line by line. |
| 25–35 | Run it live. Discuss the gap between Task Completion and Tool Correctness. |
| 35–50 | `evals/eval_rag_agent.py`: retrieval metrics need `retrieval_context`, precision/recall need `expected_output`. |
| 50–60 | `evals/eval_chatbot_combined.py`: why tool correctness can't run on a `ConversationalTestCase`. |
| 60+ | `eval_agent_synthesized.py`: stop hand-writing goldens; let the Synthesizer do it. |

---

## Reality checks before teaching

DeepEval's integration surface evolves. Before your first session, run the demo end-to-end
once and confirm:

- The model names in the code (`deepseek-v4.1-flash`, `claude-haiku-5-5`) are still
  served by your endpoint.
- `from deepeval.integrations.langchain import CallbackHandler` works with the pinned
  DeepEval version (`4.3.6` in `uv.lock`).
- `agents/agent_instrumented.py` starts `tools/mcp_server.py` - this only works through `uv run`, because
  the subprocess is launched as `python` from PATH.
- `ToolCorrectnessMetric` on `ToolCall` objects depends on a small local patch in
  `.venv/.../deepeval/test_case/llm_test_case.py`; a deepeval reinstall removes it. See
  `AGENTS.md` → "Known issues".
- `evals/eval_red_team_security.py` runs `RedTeamer` with `_upload_to_confident=False`. Uploading a
  risk assessment needs the Confident **Enterprise** plan; with a smaller plan `red_team()` fails
  before it can save the local JSON.

Fix any version issue once, then it's solid for the whole course.
