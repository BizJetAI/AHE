#!/usr/bin/env python3
"""AHE (Agentic Harness Engineering) — Main Orchestrator.

Implements the closed-loop: evaluate → analyze → improve.
Each iteration runs the coding agent against tasks, analyzes failures,
and evolves the harness. Git-tracks all workspace changes.

Usage:
    python evolve.py --max-iterations 5 --target-pass-rate 0.9
"""

import argparse
import json
import os
import subprocess
import sys
import time

import yaml

from dataset.tasks import get_builtin_tasks
from evaluator.runner import Evaluator
from analyzer.debugger import AgentDebugger
from improver.evolve_agent import EvolveAgent


def git_init(workspace_dir: str) -> bool:
    try:
        subprocess.run(["git", "init"], cwd=workspace_dir, capture_output=True, check=True)
        subprocess.run(["git", "add", "-A"], cwd=workspace_dir, capture_output=True, check=True)
        subprocess.run(
            ["git", "commit", "-m", "Initial harness (iteration 0)"],
            cwd=workspace_dir, capture_output=True, check=True,
            env={**os.environ, "GIT_AUTHOR_NAME": "AHE", "GIT_AUTHOR_EMAIL": "ahe@local",
                 "GIT_COMMITTER_NAME": "AHE", "GIT_COMMITTER_EMAIL": "ahe@local"},
        )
        return True
    except Exception:
        return False


def git_commit(workspace_dir: str, message: str) -> bool:
    try:
        subprocess.run(["git", "add", "-A"], cwd=workspace_dir, capture_output=True, check=True)
        result = subprocess.run(
            ["git", "diff", "--cached", "--stat"],
            cwd=workspace_dir, capture_output=True, text=True,
        )
        if not result.stdout.strip():
            return False
        subprocess.run(
            ["git", "commit", "-m", message],
            cwd=workspace_dir, capture_output=True, check=True,
            env={**os.environ, "GIT_AUTHOR_NAME": "AHE", "GIT_AUTHOR_EMAIL": "ahe@local",
                 "GIT_COMMITTER_NAME": "AHE", "GIT_COMMITTER_EMAIL": "ahe@local"},
        )
        return True
    except Exception:
        return False


def git_log(workspace_dir: str) -> str:
    try:
        result = subprocess.run(
            ["git", "log", "--oneline", "--all"],
            cwd=workspace_dir, capture_output=True, text=True,
        )
        return result.stdout
    except Exception:
        return "(git not available)"


def verify_predictions(previous_manifests, previous_results, current_results):
    verifications = []
    prev_tasks = previous_results.get("tasks", {})
    curr_tasks = current_results.get("tasks", {})

    for manifest in previous_manifests:
        predicted = manifest.get("predicted_impact", {})
        predicted_flips = predicted.get("tasks_should_flip", [])
        file_edited = manifest.get("file", "unknown")

        actual_flips = []
        for task_id in predicted_flips:
            was_fail = not prev_tasks.get(task_id, False)
            now_pass = curr_tasks.get(task_id, False)
            if was_fail and now_pass:
                actual_flips.append(task_id)

        accuracy = len(actual_flips) / len(predicted_flips) if predicted_flips else 0
        verifications.append({
            "file": file_edited,
            "predicted_flips": predicted_flips,
            "actual_flips": actual_flips,
            "accuracy": accuracy,
        })

    return verifications


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║    AHE — Agentic Harness Engineering (Prototype)        ║
║    Observability-Driven Automatic Evolution              ║
║    Paper: arxiv.org/abs/2604.25850                       ║
╚══════════════════════════════════════════════════════════╝
""")


def print_iteration_summary(iteration, summary, manifests, verifications):
    pass_rate = summary.get("pass_rate", 0)
    passed = summary.get("passed", 0)
    total = summary.get("total", 0)
    bar_len = 30
    filled = int(bar_len * pass_rate)
    bar = "█" * filled + "░" * (bar_len - filled)

    print(f"\n{'='*60}")
    print(f"  Iteration {iteration} Summary")
    print(f"{'='*60}")
    print(f"  Pass rate: [{bar}] {pass_rate:.0%} ({passed}/{total})")

    tasks = summary.get("tasks", {})
    passed_ids = [k for k, v in tasks.items() if v]
    failed_ids = [k for k, v in tasks.items() if not v]
    if passed_ids:
        print(f"  ✓ Passed: {', '.join(passed_ids)}")
    if failed_ids:
        print(f"  ✗ Failed: {', '.join(failed_ids)}")

    if manifests:
        print(f"\n  Harness edits ({len(manifests)}):")
        for m in manifests:
            predicted = m.get("predicted_impact", {})
            flips = predicted.get("tasks_should_flip", [])
            print(f"    → {m.get('file', '?')}: expects to flip {flips}")

    if verifications:
        print(f"\n  Prediction verification (from previous iteration):")
        for v in verifications:
            predicted = v["predicted_flips"]
            actual = v["actual_flips"]
            acc = v["accuracy"]
            print(f"    {v['file']}: predicted {predicted}, actual flips {actual} ({acc:.0%} accuracy)")

    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="AHE — Agentic Harness Engineering")
    parser.add_argument("--max-iterations", type=int, default=10)
    parser.add_argument("--target-pass-rate", type=float, default=0.9)
    parser.add_argument("--config", type=str, default="config.yaml")
    args = parser.parse_args()

    print_banner()

    config_path = os.path.join(os.path.dirname(__file__), args.config)
    if os.path.exists(config_path):
        with open(config_path) as f:
            config = yaml.safe_load(f)
    else:
        config = {}

    config["max_iterations"] = args.max_iterations
    config["target_pass_rate"] = args.target_pass_rate

    base_dir = os.path.dirname(os.path.abspath(__file__))
    workspace_dir = os.path.join(base_dir, config.get("workspace_dir", "workspace"))
    traces_dir = os.path.join(base_dir, config.get("traces_dir", "traces"))
    analysis_dir = os.path.join(base_dir, config.get("analysis_dir", "analysis"))
    results_dir = os.path.join(base_dir, config.get("results_dir", "results"))

    os.makedirs(traces_dir, exist_ok=True)
    os.makedirs(analysis_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)

    has_git = git_init(workspace_dir)
    if has_git:
        print("  [git] Workspace repo initialized")
    else:
        print("  [git] Git not available — edits won't be version-tracked")

    tasks = get_builtin_tasks()
    print(f"  Loaded {len(tasks)} coding tasks")
    print(f"  Target pass rate: {args.target_pass_rate:.0%}")
    print(f"  Max iterations: {args.max_iterations}")
    print()

    evaluator = Evaluator(config, workspace_dir)
    debugger = AgentDebugger(config)
    evolver = EvolveAgent(config, workspace_dir)

    pass_rate_history = []
    previous_manifests = None
    previous_summary = None

    for iteration in range(1, args.max_iterations + 1):
        print(f"{'─'*60}")
        print(f"  ITERATION {iteration}")
        print(f"{'─'*60}")

        print(f"\n  Phase 1: EVALUATE (running {len(tasks)} tasks)")
        traces = evaluator.evaluate(tasks, iteration)
        summary = evaluator.save_traces(traces, iteration, traces_dir)
        pass_rate = summary["pass_rate"]
        pass_rate_history.append(pass_rate)

        verifications = None
        if previous_manifests and previous_summary:
            verifications = verify_predictions(previous_manifests, previous_summary, summary)
            iter_results_dir = os.path.join(results_dir, f"iteration_{iteration}")
            os.makedirs(iter_results_dir, exist_ok=True)
            with open(os.path.join(iter_results_dir, "verifications.json"), "w") as f:
                json.dump(verifications, f, indent=2)

        if pass_rate >= args.target_pass_rate:
            print_iteration_summary(iteration, summary, [], verifications)
            print(f"  🎯 Target pass rate reached! ({pass_rate:.0%} >= {args.target_pass_rate:.0%})")
            break

        print(f"\n  Phase 2: ANALYZE (distilling traces into reports)")
        trace_dicts = [t.to_dict() for t in traces]
        analysis = debugger.analyze(trace_dicts, iteration, analysis_dir, workspace_dir)
        print(f"    Analyzed {analysis['fail_count']} failures, {analysis['pass_count']} passes")

        print(f"\n  Phase 3: IMPROVE (evolving harness)")
        manifests = evolver.improve(analysis, iteration, results_dir, previous_manifests=previous_manifests)
        print(f"    Applied {len(manifests)} harness edits")

        if has_git:
            committed = git_commit(
                workspace_dir,
                f"Iteration {iteration}: {pass_rate:.0%} pass rate ({summary['passed']}/{summary['total']})",
            )
            if committed:
                print(f"    [git] Changes committed")

        print_iteration_summary(iteration, summary, manifests, verifications)

        previous_manifests = manifests
        previous_summary = summary

    print(f"\n{'═'*60}")
    print(f"  EVOLUTION COMPLETE")
    print(f"{'═'*60}")
    print(f"\n  Pass rate progression:")
    for i, pr in enumerate(pass_rate_history, 1):
        bar_len = 30
        filled = int(bar_len * pr)
        bar = "█" * filled + "░" * (bar_len - filled)
        marker = " ←" if i == len(pass_rate_history) else ""
        print(f"    Iter {i:2d}: [{bar}] {pr:.0%}{marker}")

    if has_git:
        print(f"\n  Git history:")
        print(f"  {git_log(workspace_dir)}")

    print(f"\n  Artifacts saved to:")
    print(f"    Traces:   {traces_dir}/")
    print(f"    Analysis: {analysis_dir}/")
    print(f"    Results:  {results_dir}/")
    print(f"    Harness:  {workspace_dir}/")
    print()


if __name__ == "__main__":
    main()
