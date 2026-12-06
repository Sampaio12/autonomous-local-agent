"""Example: register and use a custom skill, then run a goal with it.

Custom skills are plain Python functions added to the registry.
They must declare whether they mutate anything.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.agent import Agent
from agent.skills import SKILLS


def skill_word_count(path: str) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    return {"path": path, "words": len(text.split())}


SKILLS["word_count"] = {
    "fn": skill_word_count,
    "mutating": False,
    "description": "Count words in a file (custom skill example).",
}

if __name__ == "__main__":
    print("word_count on README.md:", skill_word_count("README.md"))
    agent = Agent("data-demo", approver=lambda step: True)
    result = agent.run("show system info")
    print("Agent score:", result["score"])
    agent.close()
