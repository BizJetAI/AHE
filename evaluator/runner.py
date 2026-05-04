"""Evaluator: runs the coding agent against each task and collects traces."""

import json
import os
import time
from dataclasses import dataclass, field

from dataset.tasks import CodingTask
from agent.coding_agent import CodingAgent
from evaluator.sandbox import LocalSandbox, ExecutionResult


@dataclass
class TaskTrace:
    """Full execution trace for a single task."""
    task_id: str
    task_title: str
    task_difficulty: str
    steps: list[dict] = field(default_factory=list)
    solution_code: str = ""
    execution_result: ExecutionResult | None = None
    passed: bool = False
    duration_seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "task_title": self.task_title,
            "task_difficulty": self.task_difficulty,
            "steps": self.steps,
            "solution_code": self.solution_code,
            "passed": self.passed,
            "duration_seconds": self.duration_seconds,
            "execution": {
                "stdout": self.execution_result.stdout if self.execution_result else "",
                "stderr": self.execution_result.stderr if self.execution_result else "",
                "timed_out": self.execution_result.timed_out if self.execution_result else False,
                "return_code": self.execution_result.return_code if self.execution_result else -1,
            } if self.execution_result else None,
        }


class Evaluator:
    """Runs the coding agent on each task, records traces and outcomes."""

    def __init__(self, config: dict, workspace_dir: str):
        self.config = config
        self.workspace_dir = workspace_dir
        self.sandbox = LocalSandbox(timeout_seconds=config.get("task_timeout_seconds", 30))

    def evaluate(self, tasks: list[CodingTask], iteration: int) -> list[TaskTrace]:
        """Run all tasks and return traces."""
        traces = []
        agent = CodingAgent(self.config, self.workspace_dir)

        for i, task in enumerate(tasks, 1):
            print(f"  [{i}/{len(tasks)}] {task.title} ({task.difficulty})...", end=" ", flush=True)
            start = time.time()

            try:
                solution_code, steps = agent.solve(task)
                duration = time.time() - start

                if solution_code.strip():
                    exec_result = self.sandbox.execute(solution_code, task.test_code)
                else:
                    exec_result = ExecutionResult(
                        passed=False, stdout="", stderr="Agent produced empty solution",
                        timed_out=False, return_code=-1,
                    )

                trace = TaskTrace(
                    task_id=task.id,
                    task_title=task.title,
                    task_difficulty=task.difficulty,
                    steps=steps,
                    solution_code=solution_code,
                    execution_result=exec_result,
                    passed=exec_result.passed,
                    duration_seconds=duration,
                )
            except Exception as e:
                duration = time.time() - start
                trace = TaskTrace(
                    task_id=task.id,
                    task_title=task.title,
                    task_difficulty=task.difficulty,
                    steps=[{"role": "error", "content": str(e)}],
                    solution_code="",
                    passed=False,
                    duration_seconds=duration,
                )

            status = "PASS" if trace.passed else "FAIL"
            print(f"{status} ({duration:.1f}s)")
            traces.append(trace)

        return traces

    def save_traces(self, traces: list[TaskTrace], iteration: int, traces_dir: str):
        """Save traces to disk."""
        iter_dir = os.path.join(traces_dir, f"iteration_{iteration}")
        os.makedirs(iter_dir, exist_ok=True)

        for trace in traces:
            trace_path = os.path.join(iter_dir, f"{trace.task_id}.json")
            with open(trace_path, "w") as f:
                json.dump(trace.to_dict(), f, indent=2)

        summary = {
            "iteration": iteration,
            "total": len(traces),
            "passed": sum(1 for t in traces if t.passed),
            "failed": sum(1 for t in traces if not t.passed),
            "pass_rate": sum(1 for t in traces if t.passed) / len(traces) if traces else 0,
            "tasks": {t.task_id: t.passed for t in traces},
        }
        with open(os.path.join(iter_dir, "summary.json"), "w") as f:
            json.dump(summary, f, indent=2)

        return summary
