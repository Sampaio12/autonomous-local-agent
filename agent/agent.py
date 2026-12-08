"""Core agent: propose -> approve -> execute -> evaluate -> learn.

Read-only steps run immediately. Mutating steps require an explicit
interactive approval; the CLI has no unattended approval switch.
Unexpected approval or audit failures stop execution (fail-closed).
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
            # Persist intent before invoking a skill. If the audit store is
            # unavailable, the operation must not begin.
            self.audit.append("step_started", {"step": step.to_dict()})
            result = run_skill(step.skill, **args)
            self.audit.append("step_executed", {"step": step.to_dict(), "result": str(result)[:500]})
            return StepResult(step.description, success=True, detail=str(result)[:500])
        except Exception as exc:  # noqa: BLE001 - record any skill failure
            self.audit.append("step_failed", {"step": step.to_dict(), "error": str(exc)})
            return StepResult(step.description, success=False, detail=str(exc))

    def close(self) -> None:
        self.memory.close()


__all__ = ["Agent", "ApprovalDenied", "AuditIntegrityError", "interactive_approver"]
