"""Task planner: turns a goal into an ordered list of steps.

Rule-based and fully local. A goal is split into sentences/clauses,
each clause becomes a step, and each step is matched to the best
available skill. Steps are labelled ``read`` (safe, no side effects)
or ``write`` (mutating — always needs human approval before running).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Step:
    description: str
    skill: str
    args: dict = field(default_factory=dict)
    mutating: bool = False

    def to_dict(self) -> dict:
        return {
            "description": self.description,
            "skill": self.skill,
            "args": self.args,
            "mutating": self.mutating,
        }


# Keyword -> (skill, mutating). Checked in order; first match wins.
_SKILL_RULES: list[tuple[list[str], str, bool]] = [
    (["system", "machine", "about this"], "system_info", False),
    (["summar", "resum"], "summarize_file", False),
    (["count", "how many", "quant"], "count_lines", False),
    (["list", "show", "what is in", "invent"], "list_directory", False),
    (["note", "remember", "save"], "save_note", True),
]


def _match_skill(text: str) -> tuple[str, bool]:
    lowered = text.lower()
    for keywords, skill, mutating in _SKILL_RULES:
        if any(k in lowered for k in keywords):
            return skill, mutating
    return "echo", False


def plan(goal: str) -> list[Step]:
    """Split *goal* into steps. Raises ValueError on an empty goal."""
    goal = goal.strip()
    if not goal:
        raise ValueError("Goal must not be empty")
    clauses = [c.strip() for c in re.split(r"[;\n]+|(?<=[.!?])\s+", goal) if c.strip()]
    steps = []
    for clause in clauses:
        skill, mutating = _match_skill(clause)
        steps.append(Step(description=clause, skill=skill, mutating=mutating))
    return steps
