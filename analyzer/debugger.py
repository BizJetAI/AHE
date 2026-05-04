"""Agent Debugger: distills raw traces into layered, sourced analysis reports.

This implements Experience Observability — compressing millions of tokens of raw
trace data into actionable reports that the Evolve Agent can consume.
"""

import json
import os

import anthropic


class AgentDebugger:
    """Analyzes execution traces to identify failure patterns and root causes."""

    def __init__(self, config: dict):
        self.client = anthropic.Anthropic()
        self.model = config.get("analyzer_model", "claude-sonnet-4-20250514")

    def analyze(self, traces: list[dict], iteration: int, analysis_dir: str, workspace_dir: str) -> dict:
        iter_dir = os.path.join(analysis_dir, f"iteration_{iteration}")
        os.makedirs(os.path.join(iter_dir, "detail"), exist_ok=True)

        harness_context = self._load_harness_context(workspace_dir)
        failed = [t for t in traces if not t["passed"]]
        passed = [t for t in traces if t["passed"]]

        detail_reports = {}
        for trace in failed:
            report = self._analyze_single_task(trace, harness_context)
            detail_reports[trace["task_id"]] = report
            detail_path = os.path.join(iter_dir, "detail", f"{trace['task_id']}.md")
            with open(detail_path, "w") as f:
                f.write(report)

        overview = self._generate_overview(traces, detail_reports, harness_context)
        with open(os.path.join(iter_dir, "overview.md"), "w") as f:
            f.write(overview)

        return {
            "overview": overview,
            "details": detail_reports,
            "pass_count": len(passed),
            "fail_count": len(failed),
        }

    def _load_harness_context(self, workspace_dir: str) -> str:
        context_parts = []
        for fname in ["systemprompt.md", "memory.md"]:
            path = os.path.join(workspace_dir, fname)
            if os.path.exists(path):
                with open(path) as f:
                    content = f.read().strip()
                    if content:
                        context_parts.append(f"### {fname}\n```\n{content}\n```")

        skills_dir = os.path.join(workspace_dir, "skills")
        if os.path.exists(skills_dir):
            for fname in sorted(os.listdir(skills_dir)):
                if fname.endswith(".md"):
                    with open(os.path.join(skills_dir, fname)) as f:
                        context_parts.append(f"### skills/{fname}\n```\n{f.read().strip()}\n```")

        return "\n\n".join(context_parts)

    def _analyze_single_task(self, trace: dict, harness_context: str) -> str:
        steps_text = json.dumps(trace["steps"][:20], indent=2)
        if len(steps_text) > 8000:
            steps_text = steps_text[:8000] + "\n... (truncated)"

        prompt = f"""Analyze this failed coding task execution and identify the root cause.

## Task
- ID: {trace['task_id']}
- Title: {trace['task_title']}
- Difficulty: {trace['task_difficulty']}

## Agent's Solution Code
```python
{trace.get('solution_code', '(no solution produced)')}
```

## Execution Result
- Passed: {trace['passed']}
- stdout: {trace.get('execution', {}).get('stdout', '')}
- stderr: {trace.get('execution', {}).get('stderr', '')}
- Timed out: {trace.get('execution', {}).get('timed_out', False)}

## Agent Trace (steps)
{steps_text}

## Current Harness
{harness_context}

---

Provide a focused analysis with:
1. **What went wrong**: Describe the specific failure
2. **Root cause**: Why did the agent produce this incorrect solution?
3. **Harness gap**: What could the system prompt, skills, or memory include to prevent this?
4. **Suggested fix**: A specific, actionable improvement to a harness component

Be concise and specific."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text
        except Exception as e:
            return f"Analysis failed: {e}"

    def _generate_overview(self, traces: list[dict], detail_reports: dict, harness_context: str) -> str:
        pass_rate = sum(1 for t in traces if t["passed"]) / len(traces) if traces else 0
        passed_ids = [t["task_id"] for t in traces if t["passed"]]
        failed_ids = [t["task_id"] for t in traces if not t["passed"]]

        details_summary = ""
        for task_id, report in detail_reports.items():
            summary = report[:500] + ("..." if len(report) > 500 else "")
            details_summary += f"\n### {task_id}\n{summary}\n"

        prompt = f"""You are the Agent Debugger in an AHE (Agentic Harness Engineering) loop.
Analyze the results of this evaluation iteration and produce an overview report.

## Results Summary
- Pass rate: {pass_rate:.1%} ({len(passed_ids)}/{len(traces)})
- Passed: {', '.join(passed_ids) if passed_ids else 'none'}
- Failed: {', '.join(failed_ids) if failed_ids else 'none'}

## Per-Task Failure Analysis
{details_summary}

## Current Harness
{harness_context}

---

Produce an overview report with:
1. **Overall Assessment**: How is the agent performing?
2. **Systemic Patterns**: Common themes across failures?
3. **Root Cause Categories**: Group failures by root cause type
4. **Priority Improvements**: Top 3 harness changes that would fix the most failures
5. **What's Working**: What does the harness do well currently?

Focus on actionable insights that the Evolve Agent can use to improve the harness."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=3000,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text
        except Exception as e:
            return f"Overview generation failed: {e}"
