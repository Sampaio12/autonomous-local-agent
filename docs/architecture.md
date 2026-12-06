# Architecture

## Loop

```
goal
  -> planner.plan()          # goal -> ordered steps, each matched to a skill
  -> approval gate           # mutating steps need a human "yes"
  -> skills.run_skill()      # local, stdlib-only capabilities
  -> evaluator.evaluate()    # transparent 0..1 score
  -> memory.add_lesson()     # lesson stored for the next run
  -> audit.append()          # every step in the HMAC-chained log
```

## Components

| Module | Responsibility |
|---|---|
| `agent/planner.py` | Goal -> steps (read vs. mutating) |
| `agent/skills.py` | Skill registry (read-only + one mutating skill) |
| `agent/agent.py` | The loop + human approval gate |
| `agent/memory.py` | SQLite: facts, task history, lessons |
| `agent/evaluator.py` | Rule-based scoring + lesson generation |
| `agent/audit.py` | HMAC-SHA256 chained JSONL audit log |
| `agent/cli.py` | `run`, `skills`, `audit`, `memory`, `demo` |

## Safety invariants

1. A mutating step never runs without approval — the check happens
   in `Agent._execute_step`, not in the skill.
2. A failed audit verification raises before any goal runs.
3. Skills cannot reach the network or a shell; they only read files,
   list directories, or append a note the human approved.
4. The agent never rewrites its own code. "Self-improvement" means
   recording lessons and facts in memory, not self-modification.
5. Secrets: the HMAC key comes from `ALA_HMAC_KEY` (hex, >=16 bytes)
   and is never written to disk by the agent.
