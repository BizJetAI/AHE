"""Evolve Agent: proposes evidence-backed harness edits with falsifiable predictions.

This implements Decision Observability — every edit comes with a change manifest
containing failure evidence, root cause, the fix, and predicted impact. Predictions
are verified against the next iteration's results.
"""

import json
import os

import anthropic


class EvolveAgent:
    """Proposes harness improvements based on analysis reports."""

    EDITABLE_FILES = [
        "systemprompt.md",
        "memory.md",
        "skills/debug_test.md",
        "skills/edge_cases.md",
        "skills/algorithm_guide.md",
        "skills/code_quality.md",
    ]

    def __init__(self, config: dict, workspace_dir: str):
        self.client = anthropic.Anthropic()
        self.model = config.get("improver_model", "claude-sonnet-4-20250514")
        self.workspace_dir = workspace_dir

    def improve(self, analysis: dict, iteration: int, results_dir: str, previous_manifests: list[dict] | None = None) -> list[dict]:
        harness_state = self._load_harness_state()
        falsification_report = ""
        if previous_manifests:
            falsification_report = self._build_falsification_report(previous_manifests, analysis)

        manifests = self._propose_edits(analysis, harness_state, falsification_report, iteration)

        for manifest in manifests:
            self._apply_edit(manifest)

        iter_dir = os.path.join(results_dir, f"iteration_{iteration}")
        os.makedirs(iter_dir, exist_ok=True)
        with open(os.path.join(iter_dir, "manifests.json"), "w") as f:
            json.dump(manifests, f, indent=2)

        return manifests

    def _load_harness_state(self) -> dict:
        state = {}
        for relpath in self.EDITABLE_FILES:
            fullpath = os.path.join(self.workspace_dir, relpath)
            if os.path.exists(fullpath):
                with open(fullpath) as f:
                    state[relpath] = f.read()
            else:
                state[relpath] = "(file does not exist yet)"
        return state

    def _build_falsification_report(self, previous_manifests: list[dict], current_analysis: dict) -> str:
        lines = ["## Falsification Report (Previous Predictions vs. Actual)\n"]
        for manifest in previous_manifests:
            predicted = manifest.get("predicted_impact", {})
            predicted_flips = predicted.get("tasks_should_flip", [])
            file_edited = manifest.get("file", "unknown")
            lines.append(f"### Edit to `{file_edited}`")
            lines.append(f"- Predicted tasks to flip: {predicted_flips}")
            lines.append(f"- Rationale: {predicted.get('rationale', 'none')}")
            lines.append("")
        return "\n".join(lines)

    def _propose_edits(self, analysis: dict, harness_state: dict, falsification_report: str, iteration: int) -> list[dict]:
        harness_text = ""
        for fname, content in harness_state.items():
            harness_text += f"\n### {fname}\n```\n{content}\n```\n"

        tools = [
            {
                "name": "edit_harness_file",
                "description": (
                    "Edit a harness component file. You must provide all four fields of the "
                    "change manifest: evidence, root_cause, new_content, and predicted_impact."
                ),
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "file": {
                            "type": "string",
                            "description": "Relative path within workspace. One of: " + ", ".join(self.EDITABLE_FILES),
                        },
                        "evidence": {
                            "type": "string",
                            "description": "Specific failure evidence from traces that motivates this edit.",
                        },
                        "root_cause": {
                            "type": "string",
                            "description": "Why the agent failed — the underlying cause this edit addresses.",
                        },
                        "new_content": {
                            "type": "string",
                            "description": "The complete new content for the file.",
                        },
                        "predicted_impact": {
                            "type": "object",
                            "description": "Prediction of which tasks should improve.",
                            "properties": {
                                "tasks_should_flip": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "Task IDs expected to flip from fail to pass.",
                                },
                                "rationale": {
                                    "type": "string",
                                    "description": "Why you expect these tasks to flip.",
                                },
                            },
                            "required": ["tasks_should_flip", "rationale"],
                        },
                    },
                    "required": ["file", "evidence", "root_cause", "new_content", "predicted_impact"],
                },
            }
        ]

        prompt = f"""You are the Evolve Agent in an AHE (Agentic Harness Engineering) loop.
Your job is to improve the coding agent's harness based on failure analysis.

## Iteration {iteration}

## Analysis Overview
{analysis.get('overview', 'No overview available.')}

## Failed Task Details
{self._format_details(analysis.get('details', {}))}

## Current Harness State
{harness_text}

{falsification_report}

---

## Rules
1. You MUST use the `edit_harness_file` tool for each change you want to make.
2. Each edit MUST include all four manifest fields (evidence, root_cause, new_content, predicted_impact).
3. Focus on the highest-impact changes first.
4. You can edit multiple files, but be surgical.
5. The system prompt (`systemprompt.md`) is the most powerful lever.
6. Skills files (`skills/*.md`) add specialized knowledge.
7. Memory (`memory.md`) records lessons learned across iterations.
8. Predicted impact must name SPECIFIC task IDs you expect to flip.

Make 1-3 targeted edits that address the most common failure patterns."""

        try:
            messages = [{"role": "user", "content": prompt}]
            manifests = []

            for turn in range(5):
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=8000,
                    tools=tools,
                    messages=messages,
                )

                assistant_content = []
                for block in response.content:
                    if block.type == "text":
                        assistant_content.append({"type": "text", "text": block.text})
                    elif block.type == "tool_use":
                        assistant_content.append({
                            "type": "tool_use",
                            "id": block.id,
                            "name": block.name,
                            "input": block.input,
                        })
                        if block.name == "edit_harness_file":
                            manifests.append(block.input)

                messages.append({"role": "assistant", "content": assistant_content})

                if response.stop_reason == "tool_use":
                    tool_results = []
                    for block in response.content:
                        if block.type == "tool_use":
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": f"Edit recorded for {block.input.get('file', 'unknown')}.",
                            })
                    messages.append({"role": "user", "content": tool_results})
                else:
                    break

            return manifests

        except Exception as e:
            print(f"  [!] Evolve agent error: {e}")
            return []

    def _format_details(self, details: dict) -> str:
        if not details:
            return "No detailed analysis available."
        parts = []
        for task_id, report in details.items():
            truncated = report[:1000] + ("..." if len(report) > 1000 else "")
            parts.append(f"### {task_id}\n{truncated}")
        return "\n\n".join(parts)

    def _apply_edit(self, manifest: dict):
        relpath = manifest.get("file", "")
        new_content = manifest.get("new_content", "")
        if not relpath or not new_content:
            return
        fullpath = os.path.join(self.workspace_dir, relpath)
        os.makedirs(os.path.dirname(fullpath), exist_ok=True)
        with open(fullpath, "w") as f:
            f.write(new_content)
        print(f"    -> Edited {relpath}")
