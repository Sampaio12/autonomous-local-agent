"""Tests for the Autonomous Local Agent (stdlib only: unittest)."""

import json
import os
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.agent import Agent
from agent.audit import AuditIntegrityError, AuditLog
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
            log = AuditLog(Path(tmp) / "audit.jsonl", key=key)
            log.append("goal_received", {"goal": "test"})
            log.append("step_executed", {"step": "echo"})
            self.assertTrue(log.verify())
            # Tamper with the first entry.
            entries = log.entries()
            entries[0]["details"] = {"goal": "forged"}
            with (Path(tmp) / "audit.jsonl").open("w") as fh:
                for entry in entries:
                    fh.write(json.dumps(entry) + "\n")
            self.assertFalse(log.verify())
            with self.assertRaises(AuditIntegrityError):
                log.verify_or_raise()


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
            agent.close()

    def test_mutating_step_blocked_without_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Agent(tmp, approver=lambda step: False)  # refuse everything
            result = agent.run("save note: hello world")
            self.assertTrue(result["results"][0]["refused"])
            self.assertEqual(result["score"], 1.0)  # refusal is not a failure
            agent.close()

    def test_mutating_step_runs_with_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Agent(tmp, approver=lambda step: True)
            result = agent.run("save note: hello world")
            self.assertTrue(result["results"][0]["success"])
            agent.close()


if __name__ == "__main__":
    unittest.main()
