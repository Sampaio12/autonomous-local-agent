"""Skill registry: small, safe, local capabilities.

Every skill declares whether it mutates anything. Read-only skills
run freely; mutating skills only run after a human approves the
specific proposed action. Skills never touch the network and never
run shell commands — the agent is deliberately not a shell.
"""

from __future__ import annotations

import os
import platform
from pathlib import Path


class SkillError(Exception):
    """A skill failed to run (bad input, missing file, ...)."""


def _safe_path(path: str) -> Path:
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise SkillError(f"Path does not exist: {path}")
    return p


def skill_echo(text: str = "") -> str:
    return text


def skill_system_info() -> dict:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu_count": os.cpu_count(),
    }


def skill_list_directory(path: str = ".") -> list[str]:
    p = _safe_path(path)
    if not p.is_dir():
        raise SkillError(f"Not a directory: {path}")
    return sorted(entry.name for entry in p.iterdir())


def skill_count_lines(path: str) -> dict:
    p = _safe_path(path)
    if not p.is_file():
        raise SkillError(f"Not a file: {path}")
    text = p.read_text(encoding="utf-8", errors="replace")
    return {"path": str(p), "lines": len(text.splitlines()), "chars": len(text)}


def skill_summarize_file(path: str, max_chars: int = 500) -> dict:
    p = _safe_path(path)
    if not p.is_file():
        raise SkillError(f"Not a file: {path}")
    text = p.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return {
        "path": str(p),
        "lines": len(lines),
        "preview": text[:max_chars],
        "first_line": lines[0] if lines else "",
    }


def skill_save_note(text: str, notes_file: str = "notes.txt") -> dict:
    if not text.strip():
        raise SkillError("Note text must not be empty")
    p = Path(notes_file).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(text.strip() + "\n")
    return {"saved_to": str(p), "note": text.strip()}


SKILLS: dict[str, dict] = {
    "echo": {"fn": skill_echo, "mutating": False, "description": "Repeat text back."},
    "system_info": {"fn": skill_system_info, "mutating": False, "description": "Local system information."},
    "list_directory": {"fn": skill_list_directory, "mutating": False, "description": "List a directory."},
    "count_lines": {"fn": skill_count_lines, "mutating": False, "description": "Count lines/chars in a file."},
    "summarize_file": {"fn": skill_summarize_file, "mutating": False, "description": "Preview and summarize a text file."},
    "save_note": {"fn": skill_save_note, "mutating": True, "description": "Append a note to notes.txt (needs approval)."},
}


def run_skill(name: str, **kwargs):
    """Run a registered skill by name. Raises SkillError if unknown."""
    entry = SKILLS.get(name)
    if entry is None:
        raise SkillError(f"Unknown skill: {name}")
    return entry["fn"](**kwargs)


def list_skills() -> list[dict]:
    return [
        {"name": name, "mutating": info["mutating"], "description": info["description"]}
        for name, info in SKILLS.items()
    ]
