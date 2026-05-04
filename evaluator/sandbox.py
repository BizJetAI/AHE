"""Local subprocess sandbox for executing coding task solutions."""

import os
import subprocess
import tempfile
from dataclasses import dataclass


@dataclass
class ExecutionResult:
    """Result of running a solution against test cases."""
    passed: bool
    stdout: str
    stderr: str
    timed_out: bool
    return_code: int


class LocalSandbox:
    """Executes Python solutions in isolated temp directories with timeouts."""

    def __init__(self, timeout_seconds: int = 30):
        self.timeout = timeout_seconds

    def execute(self, solution_code: str, test_code: str) -> ExecutionResult:
        """Write solution + test to a temp dir and run the test."""
        with tempfile.TemporaryDirectory(prefix="ahe_task_") as tmpdir:
            solution_path = os.path.join(tmpdir, "solution.py")
            with open(solution_path, "w") as f:
                f.write(solution_code)

            test_path = os.path.join(tmpdir, "test_solution.py")
            with open(test_path, "w") as f:
                f.write(test_code)

            try:
                result = subprocess.run(
                    ["python3", test_path],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    cwd=tmpdir,
                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                )
                passed = result.returncode == 0 and "PASS" in result.stdout
                return ExecutionResult(
                    passed=passed,
                    stdout=result.stdout,
                    stderr=result.stderr,
                    timed_out=False,
                    return_code=result.returncode,
                )
            except subprocess.TimeoutExpired:
                return ExecutionResult(
                    passed=False, stdout="", stderr=f"Timed out after {self.timeout}s",
                    timed_out=True, return_code=-1,
                )
            except Exception as e:
                return ExecutionResult(
                    passed=False, stdout="", stderr=f"Execution error: {e}",
                    timed_out=False, return_code=-1,
                )
