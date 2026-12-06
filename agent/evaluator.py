"""Self-evaluation: score each run and turn outcomes into lessons.

Scoring is transparent and rule-based, not a black box:
- every planned step executed successfully: +1.0
- a step failed: -0.5 each
- a mutating step was refused by the human: recorded, not punished
- final score is clamped to [0, 1]

A lesson is written to memory whenever the score is below 1.0, so
the next run can consult past lessons before planning. Lessons are
proposals recorded as text — the agent never rewrites its own code.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StepResult:
    description: str
    success: bool
    refused: bool = False
    detail: str = ""


def evaluate(results: list[StepResult]) -> dict:
    if not results:
        return {"score": 0.0, "lesson": "No steps were executed; the goal produced an empty plan."}
    score = 1.0
    failures = [r for r in results if not r.success and not r.refused]
    refusals = [r for r in results if r.refused]
    score -= 0.5 * len(failures)
    score = max(0.0, min(1.0, score))
    if score >= 1.0:
        lesson = "Run completed cleanly; no correction needed."
    else:
        failed = ", ".join(r.description for r in failures) or "none"
        lesson = (
            f"Score {score:.2f}: failed steps — {failed}. "
            "Next time, verify inputs exist before planning those steps."
        )
    return {"score": score, "lesson": lesson, "failures": len(failures), "refusals": len(refusals)}
