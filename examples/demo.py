"""Demo: run the agent on a read-only goal and print the audit trail."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.agent import Agent


def main() -> None:
    agent = Agent("data-demo", approver=lambda step: True)
    result = agent.run("show system info. count lines in README.md")
    print("=== RESULT ===")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print("\n=== AUDIT ===")
    for entry in agent.audit.entries():
        print(f"- {entry['event']}: {entry['details']}")
    print(f"\nAudit chain valid: {agent.audit.verify()}")
    print(f"Lessons learned: {len(agent.memory.lessons())}")
    agent.close()


if __name__ == "__main__":
    main()
