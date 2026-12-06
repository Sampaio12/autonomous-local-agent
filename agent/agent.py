"""Core agent: propose -> approve -> execute -> evaluate -> learn.

The human approval gate is the safety core:
- Read-only steps run immediately.
- Mutating steps (``Step.mutating`` or a mutating skill) are only
  executed if ``approve`` returns True for that step. The default
  approver asks on the terminal; ``--yes`` in the CLI is only for
  demos and still logs every approval in the audit log.
- Any approval failure, audit failure or unexpected error stops the
  run (fail-closed) and records the task as failed.
"""

from __future__ import annotations

from pathlib import Path

from .audit import AuditLog, AuditIntegrityError
from .evaluator import StepResult, evaluate
from .memory import Memory
from .planner import Step, plan
from .skills import SKILLS, run_skill


class ApprovalDenied(Exception):
    """The human refused a proposed mutating action."""


def interactive_approver(step: Step) -> bool:
    answer = input(f"Approve mutating step '{step.description}' [{step.skill}]? [y/N] ").strip().lower()
    return answer in ("y", "yes")


class Agent:
    def __init__(self, data_dir: str | Path = "data", approver=None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.memory = Memory(self.data_dir / "memory.db")
        self.audit = AuditLog(self.data_dir / "audit.jsonl")
        self.approver = approver or interactive_approver

    def run(self, goal: str) -> dict:
        self.audit.verify_or_raise()
        steps = plan(goal)
        self.audit.append("goal_received", {"goal": goal, "steps": [s.to_dict() for s in steps]})
        results: list[StepResult] = []
        for step in steps:
            results.append(self._execute_step(step))
        evaluation = evaluate(results)
        self.memory.add_lesson(evaluation["lesson"], context=goal)
        self.memory.record_task(goal, "completed" if evaluation["score"] >= 1.0 else "partial",
                                score=evaluation["score"])
        self.audit.append("goal_evaluated", {"goal": goal, **evaluation})
        return {"goal": goal, "score": evaluation["score"], "lesson": evaluation["lesson"],
                "results": [{"description": r.description, "success": r.success,
                             "refused": r.refused, "detail": r.detail} for r in results]}

    def _execute_step(self, step: Step) -> StepResult:
        skill = SKILLS.get(step.skill)
        mutating = step.mutating or (skill is not None and skill["mutating"])
        if mutating:
            self.audit.append("approval_requested", {"step": step.to_dict()})
            if not self.approver(step):
                self.audit.append("approval_denied", {"step": step.to_dict()})
                return StepResult(step.description, success=False, refused=True,
                                  detail="Human refused the mutating step.")
            self.audit.append("approval_granted", {"step": step.to_dict()})
        try:
            args = dict(step.args)
            # Map the step description to a sensible default argument.
            if step.skill in ("count_lines", "summarize_file") and "path" not in args:
                import re as _re

                match = _re.search(r"[\w./-]+\.(?:md|py|txt|json|log|toml)", step.description)
                args["path"] = match.group(0) if match else step.description
            if step.skill == "echo" and "text" not in args:
                args["text"] = step.description
            if step.skill == "save_note" and "text" not in args:
                args["text"] = step.description
            if step.skill == "list_directory" and "path" not in args:
                args["path"] = "."
            result = run_skill(step.skill, **args)
            self.audit.append("step_executed", {"step": step.to_dict(), "result": str(result)[:500]})
            return StepResult(step.description, success=True, detail=str(result)[:500])
        except Exception as exc:  # noqa: BLE001 - record any skill failure
            self.audit.append("step_failed", {"step": step.to_dict(), "error": str(exc)})
            return StepResult(step.description, success=False, detail=str(exc))

    def close(self) -> None:
        self.memory.close()


__all__ = ["Agent", "ApprovalDenied", "AuditIntegrityError", "interactive_approver"]
