"""Coding agent: uses the harness (system prompt, tools, skills) to solve tasks."""

import os
import json
import anthropic

from dataset.tasks import CodingTask


class CodingAgent:
    """LLM-based coding agent that reads harness components and solves tasks."""

    def __init__(self, config: dict, workspace_dir: str):
        self.config = config
        self.workspace_dir = workspace_dir
        self.client = anthropic.Anthropic()
        self.model = config.get("model", "claude-sonnet-4-20250514")
        self.max_tokens = config.get("agent_max_tokens", 4096)

    def _load_system_prompt(self) -> str:
        prompt_path = os.path.join(self.workspace_dir, "systemprompt.md")
        if os.path.exists(prompt_path):
            with open(prompt_path) as f:
                return f.read()
        return "You are a coding assistant. Solve the given problem by writing Python code."

    def _load_skills(self) -> str:
        skills_dir = os.path.join(self.workspace_dir, "skills")
        skills_text = ""
        if os.path.exists(skills_dir):
            for fname in sorted(os.listdir(skills_dir)):
                if fname.endswith(".md"):
                    with open(os.path.join(skills_dir, fname)) as f:
                        skills_text += f"\n\n## Skill: {fname}\n{f.read()}"
        return skills_text

    def _load_memory(self) -> str:
        memory_path = os.path.join(self.workspace_dir, "memory.md")
        if os.path.exists(memory_path):
            with open(memory_path) as f:
                content = f.read().strip()
                if content:
                    return f"\n\n## Lessons Learned\n{content}"
        return ""

    def _build_tools(self) -> list[dict]:
        return [
            {
                "name": "write_solution",
                "description": (
                    "Write your Python solution code. The code should define the required "
                    "function(s) at module level. Do NOT include test code or imports of "
                    "external testing libraries."
                ),
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The complete Python solution code.",
                        }
                    },
                    "required": ["code"],
                },
            }
        ]

    def solve(self, task: CodingTask) -> tuple[str, list[dict]]:
        """Solve a coding task. Returns (solution_code, trace_steps)."""
        system_prompt = self._load_system_prompt()
        skills = self._load_skills()
        memory = self._load_memory()

        full_system = system_prompt
        if skills:
            full_system += f"\n\n---\n{skills}"
        if memory:
            full_system += f"\n\n---\n{memory}"

        user_message = (
            f"## Task: {task.title}\n\n"
            f"**Difficulty**: {task.difficulty}\n\n"
            f"**Problem**:\n{task.description}\n\n"
            f"**Required function name**: `{task.function_name}`\n\n"
            f"Write your solution using the `write_solution` tool. "
            f"The solution file will be named `solution.py` and tests will import from it."
        )

        steps = []
        solution_code = ""
        messages = [{"role": "user", "content": user_message}]
        steps.append({"role": "user", "content": user_message, "timestamp": "start"})

        for turn in range(3):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    system=full_system,
                    tools=self._build_tools(),
                    messages=messages,
                )
            except Exception as e:
                steps.append({"role": "error", "content": f"API error: {e}"})
                break

            assistant_content = []
            for block in response.content:
                if block.type == "text":
                    assistant_content.append({"type": "text", "text": block.text})
                    steps.append({"role": "assistant", "content": block.text})
                elif block.type == "tool_use":
                    assistant_content.append({
                        "type": "tool_use",
                        "id": block.id,
                        "name": block.name,
                        "input": block.input,
                    })
                    steps.append({
                        "role": "tool_call",
                        "tool": block.name,
                        "input": block.input,
                    })
                    if block.name == "write_solution":
                        solution_code = block.input.get("code", "")

            messages.append({"role": "assistant", "content": assistant_content})

            if response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        if block.name == "write_solution":
                            result_text = "Solution written successfully."
                        else:
                            result_text = f"Unknown tool: {block.name}"
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result_text,
                        })
                        steps.append({
                            "role": "tool_result",
                            "tool": block.name,
                            "result": result_text,
                        })
                messages.append({"role": "user", "content": tool_results})
            else:
                break

        return solution_code, steps
