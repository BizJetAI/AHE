# AHE — Agentic Harness Engineering

A working prototype of the closed-loop system described in the paper
**"Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses"**
([arxiv:2604.25850](https://arxiv.org/abs/2604.25850), PDF in [`paper/`](paper/agentic-harness-engineering.pdf)).

The harness — system prompts, tool descriptions, skills, and memory — is the
"clothing" around an LLM agent. AHE makes that clothing **self-tailoring**: the
agent runs its own evaluations, debugs its own failures, and rewrites its own
harness, all under three pillars of observability.

```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│   Workspace (the harness)         ┌───── Evolve Agent ──┐   │
│   ┌──────────────────────┐        │ proposes evidence-  │   │
│   │ systemprompt.md      │ ◄──────┤ backed edits with   │   │
│   │ skills/*.md          │ edit   │ predicted impact    │   │
│   │ memory.md            │        └─────────▲───────────┘   │
│   │ tool_descriptions/   │                  │               │
│   └──────────┬───────────┘                  │               │
│              │ load                  analysis reports       │
│              ▼                              │               │
│   ┌──────────────────────┐         ┌───────┴───────────┐    │
│   │ Coding Agent         │ traces  │ Agent Debugger    │    │
│   │ (solves 13 tasks)    ├────────►│ (root-causes      │    │
│   └──────────┬───────────┘         │  failures)        │    │
│              │                     └───────────────────┘    │
│              ▼                                              │
│   ┌──────────────────────┐                                  │
│   │ Local Sandbox        │                                  │
│   │ (subprocess + tests) │                                  │
│   └──────────────────────┘                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## The three observability pillars

The paper argues that closing the loop on a self-evolving agent requires three
distinct kinds of observability. AHE wires each one in concretely:

| Pillar | What it captures | Where it lives in this prototype |
| --- | --- | --- |
| **Component observability** | Every harness component is a versioned, inspectable file | `workspace/` is its own git repo; every iteration produces a commit |
| **Experience observability** | Raw traces are distilled into layered, sourced reports | `analyzer/debugger.py` writes per-task detail reports + an overview report each iteration |
| **Decision observability** | Every edit ships with evidence, root cause, fix, and a falsifiable prediction | `improver/evolve_agent.py` emits change manifests that are verified against the next iteration's results |

If a predicted improvement doesn't materialize, the falsification appears in
the *next* iteration's prompt — the system can see when it was wrong.

## Quickstart

```bash
git clone https://github.com/BizJetAI/AHE.git
cd AHE
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
python evolve.py --max-iterations 5 --target-pass-rate 0.9
```

The first run starts from a deliberately-thin harness (`workspace/systemprompt.md`
is three lines, `skills/` has one file). The loop will expand it as it learns.

## What the run produces

Each iteration writes four kinds of artifact:

- **`traces/iteration_N/`** — one JSON per task with the full agent transcript,
  solution code, and execution result, plus a `summary.json` with pass/fail per task.
- **`analysis/iteration_N/overview.md`** — the Agent Debugger's distilled report:
  systemic failure patterns, root-cause categories, top-3 recommended changes.
- **`analysis/iteration_N/detail/*.md`** — one focused report per failed task.
- **`results/iteration_N/manifests.json`** — the change manifests: for each edit,
  `{ file, evidence, root_cause, new_content, predicted_impact: { tasks_should_flip, rationale } }`.
- **`results/iteration_N/verifications.json`** — actual vs. predicted flips
  from the *previous* iteration's edits.

The `workspace/` itself is a git repo: `cd workspace && git log --oneline` shows
the harness's evolution as a history of commits.

## The benchmark

13 self-contained Python coding tasks (8 easy, 5 medium):

| ID | Task | Difficulty |
| --- | --- | --- |
| `two_sum` | Two Sum (indices) | easy |
| `reverse_string` | Reverse a string | easy |
| `valid_parentheses` | Bracket matching | easy |
| `fibonacci` | n-th Fibonacci number | easy |
| `binary_search` | Index of target in sorted array | easy |
| `merge_sorted_lists` | Merge two sorted lists | easy |
| `longest_common_prefix` | Longest common prefix | easy |
| `max_subarray` | Kadane's algorithm | medium |
| `flatten_list` | Recursive list flatten | medium |
| `group_anagrams` | Group anagrams | medium |
| `lru_cache` | LRU cache class | medium |
| `count_islands` | DFS/BFS over a grid | medium |
| `matrix_rotation` | Rotate NxN matrix 90° | medium |

Each task is a `(description, function_name, test_code)` triple in
[`dataset/tasks.py`](dataset/tasks.py). Tests run in an isolated tempdir
via subprocess with a configurable timeout.

## Configuration

[`config.yaml`](config.yaml) sets defaults that CLI flags can override:

```yaml
max_iterations: 10            # cap on the evolve loop
target_pass_rate: 0.90        # stop early once reached
model: "claude-sonnet-4-20250514"          # the coding agent
analyzer_model: "claude-sonnet-4-20250514" # the debugger
improver_model: "claude-sonnet-4-20250514" # the evolve agent
task_timeout_seconds: 30
agent_max_tokens: 4096
workspace_dir: "workspace"
traces_dir: "traces"
analysis_dir: "analysis"
results_dir: "results"
```

## Project layout

```
AHE/
├── evolve.py                 # main orchestrator (evaluate → analyze → improve)
├── config.yaml               # loop configuration
├── dataset/tasks.py          # the 13 coding tasks
├── evaluator/
│   ├── runner.py             # runs the agent against tasks, collects traces
│   └── sandbox.py            # isolated subprocess execution with timeouts
├── agent/coding_agent.py     # the LLM agent that loads the harness and solves tasks
├── analyzer/debugger.py      # Agent Debugger — Experience Observability
├── improver/evolve_agent.py  # Evolve Agent — Decision Observability
├── workspace/                # the harness (git-tracked, evolves each iteration)
│   ├── systemprompt.md
│   ├── skills/
│   ├── memory.md
│   └── tool_descriptions/
├── traces/                   # raw agent traces (generated)
├── analysis/                 # debugger reports (generated)
├── results/                  # change manifests + verifications (generated)
└── paper/agentic-harness-engineering.pdf
```

## Reading a run

After a run, the most informative places to look are:

1. `workspace/.git/` — `git log -p` shows every harness edit, with its commit message
   tying back to the iteration that produced it.
2. `analysis/iteration_N/overview.md` — the human-readable story of what failed and why.
3. `results/iteration_N/manifests.json` — the *predictions*. Compare with
   `results/iteration_N+1/verifications.json` to see how often the Evolve Agent was right.

When the predictions stop matching reality, you've found the limit of what the
current decomposition can self-improve — exactly the signal the paper argues
matters most.

## Caveats vs. the paper

This is a **simplified prototype**, not a faithful re-implementation:

- One coding-task benchmark (the paper evaluates across multiple harness types).
- Local subprocess sandbox instead of containerized isolation.
- A single LLM family across agent/debugger/improver (the paper studies cross-model setups).
- Memory is a single file; the paper's full design includes structured episodic memory.

The structure of the loop, the change manifest, and the falsification step
follow the paper directly. The goal is to make the *mechanism* legible — not to
chase benchmark numbers.

## License

MIT.
