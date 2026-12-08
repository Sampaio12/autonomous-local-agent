"""Tests for the Autonomous Local Agent (stdlib only: unittest)."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.agent import Agent
from agent.audit import AuditIntegrityError, AuditLog
from agent.cli import _build_parser
from agent.evaluator import StepResult, evaluate
from agent.memory import Memory
from agent.planner import plan
from agent.skills import list_skills, run_skill


class TestPlanner(unittest.TestCase):
    def test_splits_goal_into_steps(self):
        steps = plan("show system info. count lines in README.md")
        self.assertEqual(len(steps), 2)
        self.assertEqual(steps[0].skill, "system_info")
        self.assertEqual(steps[1].skill, "count_lines")

    def test_empty_goal_rejected(self):
        with self.assertRaises(ValueError):
            plan("   ")

    def test_save_note_is_mutating(self):
        steps = plan("save note: remember to update the docs")
        self.assertTrue(steps[0].mutating)
        self.assertEqual(steps[0].skill, "save_note")


class TestSkills(unittest.TestCase):
    def test_unknown_skill_raises(self):
        with self.assertRaises(Exception):
            run_skill("does_not_exist")

    def test_registry_lists_all(self):
        names = {s["name"] for s in list_skills()}
        self.assertIn("system_info", names)
        self.assertIn("save_note", names)
        self.assertTrue(any(s["mutating"] for s in list_skills()))

    def test_count_lines_on_real_file(self):
        result = run_skill("count_lines", path=str(Path(__file__).resolve()))
        self.assertGreater(result["lines"], 10)

    def test_system_info(self):
        info = run_skill("system_info")
        self.assertIn("python", info)


class TestMemory(unittest.TestCase):
    def test_remember_and_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            mem = Memory(Path(tmp) / "m.db")
            mem.remember("language", "python", source="test")
            self.assertEqual(mem.recall("language"), "python")
            self.assertIsNone(mem.recall("missing"))
            mem.add_lesson("verify inputs first", context="demo")
            self.assertEqual(len(mem.lessons()), 1)
            mem.record_task("demo goal", "completed", score=1.0)
            self.assertEqual(len(mem.task_history()), 1)
            mem.close()


class TestAudit(unittest.TestCase):
    def test_chain_verifies_and_tamper_breaks_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = os.urandom(32)
            path = Path(tmp) / "audit.jsonl"
            log = AuditLog(path, key=key)
            log.append("goal_received", {"goal": "test"})
            log.append("step_executed", {"step": "echo"})
            self.assertTrue(log.verify())
            entries = log.entries()
            entries[0]["details"] = {"goal": "forged"}
            with path.open("w", encoding="utf-8") as fh:
                for entry in entries:
                    fh.write(json.dumps(entry) + "\n")
            self.assertFalse(log.verify())
            with self.assertRaises(AuditIntegrityError):
                log.verify_or_raise()
            with self.assertRaises(AuditIntegrityError):
                AuditLog(path, key=key)

    def test_generated_key_is_persisted_and_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            first = AuditLog(path)
            first.append("first", {})
            second = AuditLog(path)
            self.assertEqual(first.key, second.key)
            self.assertTrue(second.verify())
            if os.name == "posix":
                mode = (Path(tmp) / ".ala_key").stat().st_mode & 0o777
                self.assertEqual(mode, 0o600)

    def test_invalid_persisted_key_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".ala_key").write_text("not-hex", encoding="ascii")
            with self.assertRaises(AuditIntegrityError):
                AuditLog(Path(tmp) / "audit.jsonl")

    def test_short_explicit_key_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(AuditIntegrityError):
                AuditLog(Path(tmp) / "audit.jsonl", key=b"short")


class TestEvaluator(unittest.TestCase):
    def test_perfect_run_scores_one(self):
        result = evaluate([StepResult("a", True), StepResult("b", True)])
        self.assertEqual(result["score"], 1.0)

    def test_failure_lowers_score_and_writes_lesson(self):
        result = evaluate([StepResult("a", True), StepResult("b", False)])
        self.assertEqual(result["score"], 0.5)
        self.assertIn("b", result["lesson"])

    def test_refusal_is_not_a_failure(self):
        result = evaluate([StepResult("a", True), StepResult("b", False, refused=True)])
        self.assertEqual(result["score"], 1.0)
        self.assertEqual(result["refusals"], 1)


class TestAgent(unittest.TestCase):
    def test_run_read_only_goal(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Agent(tmp, approver=lambda step: False)
            result = agent.run("show system info")
            self.assertEqual(result["score"], 1.0)
            self.assertEqual(len(agent.memory.task_history()), 1)
            self.assertEqual(len(agent.memory.lessons()), 1)
            self.assertIn("step_started", [e["event"] for e in agent.audit.entries()])
            agent.close()

    def test_mutating_step_blocked_without_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Agent(tmp, approver=lambda step: False)
            result = agent.run("save note: hello world")
            self.assertTrue(result["results"][0]["refused"])
            self.assertEqual(result["score"], 1.0)
            events = [e["event"] for e in agent.audit.entries()]
            self.assertIn("approval_denied", events)
            self.assertNotIn("step_started", events)
            agent.close()

    def test_mutating_step_runs_with_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Agent(tmp, approver=lambda step: True)
            result = agent.run("save note: hello world")
            self.assertTrue(result["results"][0]["success"])
            events = [e["event"] for e in agent.audit.entries()]
            self.assertLess(events.index("approval_granted"), events.index("step_started"))
            self.assertLess(events.index("step_started"), events.index("step_executed"))
            agent.close()


class TestCLI(unittest.TestCase):
    def test_run_command_has_no_unattended_approval_flag(self):
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                _build_parser().parse_args(["run", "save note: unsafe", "--yes"])


if __name__ == "__main__":
    unittest.main()
