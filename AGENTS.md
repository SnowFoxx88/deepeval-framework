# AGENTS.md

This file provides guidance to OpenCode when working with code in this repository.

**This file describes the repo as it actually is.** It was rewritten after an earlier version
documented files that no longer exist (`test_agent.py`, `test_agent_extended.py`,
`test_agent_correctness.py`, `test_safety.py` in the project root) and claimed Claude/Anthropic
models that nothing imports. If you move or rename an eval, update this file in the same change.

## Rules

- **Reporting style:** Be extremely concise. Put the conclusion first and sacrifice grammar for the sake of concision.

- **Never read `.env`.** No `Get-Content`, `cat`, `grep`, `Select-String`, editor tool
  or any other means. Not to check whether a variable is set, not to verify a value,
  and not even with the output masked. The file holds live API keys, and reading it is
  never necessary to do the work.
- **Never modify `.env` either.** Editing it requires reading it. Ask the user to make
  the change and tell you what they did.
- When you need to know the current configuration, work from the code that reads the
  variables (`llm/models.py`, `demo_call.py`), or ask the user to report the
  relevant non-secret values themselves.

## Setup

Dependencies are managed with [uv](https://docs.astral.sh/uv/), not pip. There is no
`requirements.txt` — `pyproject.toml` declares the dependencies, `uv.lock` pins the resolved
versions (commit it), and `.python-version` pins Python 3.12.

```bash
uv sync              # create/refresh .venv, install deps, install this repo editable
uv add <package>     # add a dependency (rewrites pyproject.toml + uv.lock)
uv lock --upgrade    # bump pinned versions
```

`uv sync` also installs the project itself (`deepeval-agent-demo`, editable via hatchling), so
`agents/`, `llm/` and `tools/` are importable without any `sys.path` manipulation. Editing
`pyproject.toml` without re-running `uv sync` leaves the old editable install in place.

Never activate or call `.venv\Scripts\python.exe` by hand — always go through `uv run`, which
guarantees the correct interpreter. This matters for `agents/agent_instrumented.py`: it spawns
`tools/mcp_server.py` with `"command": "python"` (resolved from PATH), and only the venv's
Python has the `mcp` package installed.

Create a `.env` file (gitignored) with:

```
OPENAI_API_KEY=sk-...        # required: agent + judge credentials
OPENAI_BASE_URL=https://...  # required: OpenAI-compatible endpoint used by llm/models.py
CONFIDENT_API_KEY=...        # optional: stream traces to Confident AI
```

- `llm/models.py` raises `RuntimeError` if `OPENAI_BASE_URL` or `OPENAI_API_KEY` is missing.
- `ANTHROPIC_API_KEY` is **not** read anywhere. `langchain-anthropic` has been removed from
  `pyproject.toml` and `uv.lock`; no module imports it, and the `anthropic` package is no
  longer installed.
- `agents/chatbot.py` builds its own `OpenAI()` client (so the SDK's default picks up
  `OPENAI_BASE_URL` as well) and passes `default_headers={"x-opencode-session": SESSION_ID}`
  from `llm`. The header is mandatory: the endpoint answers HTTP 400 without it. Its model is
  set by `LLM_MODEL` (currently `deepseek-v4.1-flash`).

Models in use:

| Where | Model |
|---|---|
| `agents/agent_plain.py`, `agents/agent_instrumented.py`, `agents/rag_agent.py`, `demo_call.py` | `deepseek-v4.1-flash` |
| `agents/chatbot.py` | `deepseek-v4.1-flash` (`LLM_MODEL`) |
| DeepEval judge (`judge_model()` / `OpenAIModel` / `model="..."` in metrics) | `claude-haiku-5-5` |
| Embeddings in `agents/rag_agent.py` | `text-embedding-3-small` |

## Running

All commands go through `uv run`. The agents are started as modules with `-m` because that keeps
`sys.path` pointing at the repo root; with the editable install `python agents/agent_plain.py`
also works now, but `-m` is the documented form. Run everything from the repo root: that is where
`.env` is found. **The files in `evals/` are
scripts, not pytest tests** — they execute at import time, so `pytest evals/` would fire every
API call at once. (It collects nothing anyway: the names are `eval_*.py`.) Run them one at a time:

```bash
# Agents stand-alone (sanity checks)
uv run python -m agents.agent_plain            # plain LangChain agent, Confident tracing only
uv run python -m agents.agent_instrumented     # same agent + DeepEval CallbackHandler + MCP tool
uv run python -m agents.rag_agent              # RAG agent (vector store + retrieval_context)
uv run python -m agents.chatbot                # interactive multi-turn chatbot (type 'quit')
uv run python demo_call.py                     # smoke test for the model wrapper

# Evaluations
uv run python evals/eval_task_completion.py         # TaskCompletionMetric (single LLMTestCase)
uv run python evals/eval_tracing_components.py      # TaskCompletion + ToolCorrectness (traced)
uv run python evals/eval_answer_relevancy.py        # AnswerRelevancy
uv run python evals/eval_prompt_alignment.py        # PromptAlignment
uv run python evals/eval_step_efficiency.py         # StepEfficiency
uv run python evals/eval_multiple_metrics.py        # AnswerRelevancy + StepEfficiency + PromptAlignment
uv run python evals/eval_custom_metric.py           # GEval "Correctness" vs expected_output
uv run python evals/eval_rag_agent.py               # Contextual Precision/Recall + AnswerRelevancy + Faithfulness
uv run python evals/eval_chatbot_combined.py        # TurnRelevancy + KnowledgeRetention + ConversationCompleteness + ConversationalGEval "Correctness"
uv run python evals/eval_agent_synthesized.py       # Synthesizer from data/policies.txt + Bias/Toxicity/PIILeakage
uv run python evals/eval_red_team_security.py       # red teaming: PIILeakage + PromptLeakage vs attacks
```

Each eval writes its last run to `.deepeval/` **relative to the current working directory**
(so both the repo root and `evals/` have one). That folder is gitignored.

## Project structure

```
agents/
  __init__.py           Makes `agents` importable as a package
  agent_plain.py        LangChain agent, two tools, Confident tracing only
  agent_instrumented.py Same agent + DeepEval CallbackHandler + MCP tool
  rag_agent.py          RAG agent over 9 policy documents
  chatbot.py            Multi-turn chatbot on the raw OpenAI SDK
data/
  policies.txt          Source document for the Synthesizer in eval_agent_synthesized.py
  goldens/
    support_agent.jsonl One JSON object per line; goldens for the support-agent evals (input, expected_output, expected_tools)
  shop_testdata.json    Orders and refund policies loaded by tools/shop.py
llm/
  __init__.py           Re-exports SESSION_ID, chat_model and judge_model
  models.py             Model factories (only explicit os.getenv reader)
tools/
  __init__.py           Re-exports TOOLS and the registry API (list/select/openai/execute)
  shop.py               Order + refund tools: data, both functions, TOOLS list
  registry.py           Adapters: LangChain tools, OpenAI schemas, direct calls
  mcp_server.py         FastMCP server exposing get_shipping_options (stdio subprocess)
demo_call.py            One-shot smoke test of chat_model()
evals/                  Playground: 11 standalone scripts + Confident AI demos (not collected)
tests/                  The pytest suite: conftest.py (fixtures, goldens, Results) + test files
INTRO_WHY_AI_EVALS.md   Course notes (repo root)
```

`evals/` and `tests/` are deliberately separate, not duplicates-in-waiting:

| Folder | Role | Rule |
|---|---|---|
| `tests/` | The maintained suite: pytest, assertions, CI | New lessons go here |
| `evals/` | The playground: top-to-bottom scripts, Confident AI demos | Change only when a demo needs it |

Nothing in `evals/` is collected, both because `testpaths = ["tests"]` and because the files are
`eval_*.py`, which does not match pytest's `test_*.py` default. Do not rename them to `test_*.py`.

| Module | What it does |
|---|---|
| `agents/agent_plain.py` | `create_agent()` from LangChain with `get_order_status` / `get_refund_policy` over in-memory dicts, built once at import (`agent` at module level, no `tool_names`). Calls `confident_trace.init()` and wraps `support_agent()` in `@confident_trace.span(type="agent", ...)`. No DeepEval code. |
| `agents/agent_instrumented.py` | The same agent logic, plus (1) `CallbackHandler` import, (2) one shared handler instance, (3) `config={"callbacks": [deepeval_callback]}` on `ainvoke`, (4) `update_current_trace(output=...)`. Differences beyond instrumentation: it loads the MCP tool `get_shipping_options` via `MultiServerMCPClient` (stdio, `nest_asyncio` applied), runs through `asyncio.run(agent.ainvoke(...))` instead of `agent.invoke(...)`, and builds exactly one agent at import (`agent = create_agent(...)`, all tools + MCP, `mcp_tools` kept at module level). Like `agent_plain.py`, there is no `build_agent()` and `support_agent(user_input)` takes no `tool_names`. |
| `agents/rag_agent.py` | `InMemoryVectorStore` + OpenAI embeddings over `POLICY_DOCS` (9 texts). One tool, `search_policies`, returns top-3 chunks and stashes them in `_last_retrieved`; the wrapper forwards them as `retrieval_context` in `update_current_trace`. |
| `agents/chatbot.py` | Raw OpenAI function-calling loop, no LangChain. `chat(user_message, history)` returns `(reply, history, tools_called)`; tool results are kept in the history so multi-turn metrics can see them. |
| `tools/shop.py` | Order and refund tools in one place: `ORDERS`, `REFUND_POLICIES`, `get_order_status()`, `get_refund_policy()`, and the `TOOLS` list. Plain Python, no framework import. |
| `tools/registry.py` | Adapters over `shop.py`, all derived from the same functions: `list_tools()` (names), `select_tools()` (LangChain), `openai_tools()` (OpenAI schemas), `execute_tool(name, args)` (direct call). A duplicate tool name fails at import. |
| `llm/models.py` | `chat_model(model, temperature=0)` for LangChain and `judge_model(model, temperature=0)` for DeepEval's `OpenAIModel`, both pinned to `OPENAI_BASE_URL` with the `x-opencode-session` header. |

### Tool library

All order/refund tools live in `tools/shop.py` as plain Python functions; `tools/registry.py`
derives the LangChain and OpenAI views from them. Nothing imports the functions directly:

| Call | Returns |
|---|---|
| `list_tools()` | `["get_order_status", "get_refund_policy"]` |
| `select_tools()` | LangChain tools for `create_agent(tools=...)` |
| `openai_tools()` | the same tools as OpenAI function definitions for the raw SDK loop |
| `execute_tool(name, args)` | runs one tool call; unknown names return `"Unknown tool: ..."` |

To add a tool: write a function with type hints and a docstring in `tools/shop.py` and append it to
the `TOOLS` list. Both output formats pick it up automatically, so no agent or registry change is
needed. Duplicate names fail at import instead of silently hiding a tool.

There is no per-call tool selection anymore: `chat(message, history)` and every agent always
expose all tools in `TOOLS`. For a smaller toolbox, edit `TOOLS` or call `create_agent` yourself.

`agent_plain.py` and `agent_instrumented.py` each build their one agent at import
(`agent = create_agent(...)`) and expose only `support_agent(user_input)`; `rag_agent.py` exposes
only `rag_support_agent(user_input)`. None of them has a `build_agent()` or a `tool_names`
argument — passing `tool_names=` raises `TypeError`. For a smaller toolbox, edit the module or
call `create_agent` yourself.

## Eval files

Every file in `evals/` follows the same shape:

1. No import bootstrap. `uv sync` installs the repo in editable mode (`pyproject.toml` +
   `[build-system]`), so `from agents.agent_instrumented import ...` and `from tools import ...`
   work from any directory. There is no `sys.path.insert` anywhere; do not add one back.
2. A local `@observe(name=...)` wrapper that calls the imported agent function.
3. `get_current_golden()` → `update_current_trace(...)` to copy `expected_output`,
   `expected_tools`, or nothing, depending on what the metric needs.
4. `EvaluationDataset(goldens=[...]).evals_iterator(metrics=[...])` and a loop that calls the
   wrapper with `golden.input`.

`eval_chatbot_combined.py` is the exception: it drives a live conversation, build a
`ConversationalTestCase` from `Turn` objects, and call `evaluate()` once (no goldens).

| Eval | Metrics (threshold) | Golden needs | Driver |
|---|---|---|---|
| `eval_task_completion.py` | TaskCompletion 0.7 | input, `actual_output` built beforehand | `evaluate([LLMTestCase])` |
| `eval_tracing_components.py` | TaskCompletion 0.7, ToolCorrectness 0.5 | `data/goldens/support_agent.jsonl` | `evals_iterator` |
| `eval_answer_relevancy.py` | AnswerRelevancy 0.7 | `data/goldens/support_agent.jsonl` | `evals_iterator` |
| `eval_prompt_alignment.py` | PromptAlignment 0.7 | `data/goldens/support_agent.jsonl` | `evals_iterator` |
| `eval_step_efficiency.py` | StepEfficiency 0.5 | `data/goldens/support_agent.jsonl` | `evals_iterator` |
| `eval_multiple_metrics.py` | AnswerRelevancy 0.7, StepEfficiency 0.5, PromptAlignment 0.7 | `data/goldens/support_agent.jsonl` | `evals_iterator` |
| `eval_custom_metric.py` | GEval "Correctness" 0.79 | `data/goldens/support_agent.jsonl` | `evals_iterator` |
| `eval_rag_agent.py` | ContextualPrecision 0.7, ContextualRecall 0.7, AnswerRelevancy 0.7, Faithfulness 0.7 | input + `expected_output` | `evals_iterator` |
| `eval_chatbot_combined.py` | TurnRelevancy 0.5, KnowledgeRetention 0.5, ConversationCompleteness 0.5, ConversationalGEval "Correctness" 0.80 | 4 hardcoded user turns, one shared conversation | `evaluate([ConversationalTestCase])` |
| `eval_agent_synthesized.py` | Bias 0.5, Toxicity 0.5, PIILeakage 0.5 | generated by `Synthesizer` from `data/policies.txt` | `evals_iterator` |
| `eval_red_team_security.py` | PIILeakage, PromptLeakage (attacks: PromptInjection, Roleplay, Base64) | none, `red_team()` generates the cases | `red_team(...)` |

Notes:

- `retrieval_context` is **never** taken from the golden. `eval_rag_agent.py` gets it because
  `agents/rag_agent.py` itself sets it on the trace.
- `ToolCorrectnessMetric` is rule-based (no judge LLM). All other metrics above are LLM-judged.
- `eval_task_completion.py` is the only eval that does not use `@observe` + `evals_iterator`;
  it calls `support_agent()` directly and evaluates the returned string.
- Judge models are passed as `judge_model("claude-haiku-5-5", temperature=0)` (DeepEval `OpenAIModel`)
  or as `model="claude-haiku-5-5"` for metrics that accept a string.

## Known issues / gotchas

- **No Git repository.** `.git` does not exist, so there is no history to recover deleted
  files from. Treat destructive operations (delete/move/overwrite) with extra care, and prefer
  asking before removing anything you did not create in this session.
- **Manual DeepEval patch.** `.venv/Lib/site-packages/deepeval/test_case/llm_test_case.py`
  contains a hand-added `try/except TypeError` around `hash(obj)` in `_make_hashable`
  (falls back to `("__unhashable__", type name)`). It keeps `ToolCorrectnessMetric` from
  crashing on `ToolMessage` objects. A reinstall/upgrade of deepeval wipes it.
- **Editable install, not a plain script folder.** `agents/`, `llm/` and `tools/` come from the
  editable install created by `uv sync` (`[tool.hatch.build.targets.wheel]` in `pyproject.toml`).
  Adding a new top-level package means adding it to that list, otherwise imports fail while
  running from another directory. Renaming a directory no longer breaks the evals.
- **MCP subprocess.** `agents/agent_instrumented.py` starts `tools/mcp_server.py` with
  `"command": "python"`, resolved from PATH. Run it through `uv run`, otherwise `mcp` may be
  missing and the agent fails at import time.
- **Two `.deepeval` cache dirs** exist (repo root and `evals/`) because the cache is written to
  the current working directory. They are gitignored; don't treat them as source.
- **Removed dependency.** `langchain-anthropic` (and its `anthropic` / `docstring-parser`
  transitive deps) were uninstalled on 2026-11-29. Nothing imports them; notes that mention
  Claude describe an earlier version.
- **Judge temperature depends on the model.** DeepEval's registry marks `claude-haiku-5-5` as
  `supports_temperature=True`, so `temperature=0` reaches the API. Models marked `False` get
  `temperature=1` and no `temperature` parameter at all, even when `judge_model(..., temperature=0)`
  is passed. Not yet verified: whether the endpoint accepts `claude-haiku-5-5` on the OpenAI-compatible route.
- **Chatbot evals are not self-judged.** `agents/chatbot.py` runs on `deepseek-v4.1-flash`, and
  the chatbot eval (`eval_chatbot_combined.py`)
  judge with `claude-haiku-5-5`. The judge is set per test in the `judge_model(...)` argument. The
  chat model is `LLM_MODEL` in `agents/chatbot.py` and cannot be changed per test.
