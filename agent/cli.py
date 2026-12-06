"""Command-line interface for the Autonomous Local Agent.

Usage:
    python -m agent run "summarize README.md" --data data
    python -m agent run "save note: buy milk" --yes --data data
    python -m agent skills
    python -m agent audit --data data
    python -m agent memory --data data
    python -m agent demo
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .agent import Agent
from .audit import AuditIntegrityError
from .memory import Memory
from .audit import AuditLog
from .skills import list_skills


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="autonomous-local-agent",
                                     description="A safe, local, self-improving agent.")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Run the agent on a goal.")
    run_p.add_argument("goal", help="Goal in plain language, e.g. 'summarize README.md'")
    run_p.add_argument("--data", default="data", help="Data directory (default: data)")
    run_p.add_argument("--yes", action="store_true",
                       help="Auto-approve mutating steps (demo only; every approval is audited).")

    sub.add_parser("skills", help="List available skills.")

    audit_p = sub.add_parser("audit", help="Verify the HMAC audit log.")
    audit_p.add_argument("--data", default="data")

    mem_p = sub.add_parser("memory", help="Show remembered facts, tasks and lessons.")
    mem_p.add_argument("--data", default="data")

    demo_p = sub.add_parser("demo", help="Run the built-in demo goal.")
    demo_p.add_argument("--data", default="data-demo")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "skills":
            for skill in list_skills():
                flag = "MUTATING" if skill["mutating"] else "read-only"
                print(f"- {skill['name']:16} [{flag:9}] {skill['description']}")
            return 0

        if args.command == "audit":
            log = AuditLog(Path(args.data) / "audit.jsonl")
            ok = log.verify()
            print(f"Audit entries: {len(log.entries())}")
            print(f"Chain valid: {ok}")
            return 0 if ok else 1

        if args.command == "memory":
            mem = Memory(Path(args.data) / "memory.db")
            print("Facts:", json.dumps(mem.all_facts(), indent=2))
            print("Tasks:", json.dumps(mem.task_history(), indent=2))
            print("Lessons:", json.dumps(mem.lessons(), indent=2))
            mem.close()
            return 0

        if args.command == "demo":
            agent = Agent(args.data, approver=lambda step: True)
            result = agent.run("show system info. count lines in README.md")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            agent.close()
            return 0

        if args.command == "run":
            approver = (lambda step: True) if args.yes else None
            agent = Agent(args.data, approver=approver)
            result = agent.run(args.goal)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            agent.close()
            return 0
    except AuditIntegrityError as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
