# Architecture

## Loop

```
goal
  -> planner.plan()          # goal -> ordered steps, each matched to a skill
  -> approval gate           # mutating steps need an interactive human "yes"
  -> audit step_started      # durable intent record before invoking a skill
  -> skills.run_skill()      # local, stdlib-only capabilities
  -> evaluator.evaluate()    # transparent 0..1 score
  -> memory.add_lesson()     # lesson stored for the next run
  -> audit.append()          # HMAC-SHA256 chained JSONL log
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

1. A mutating step is gated by interactive approval in `Agent._execute_step`.
   The normal CLI does not provide a non-interactive approval bypass.
2. A failed audit verification raises before a goal runs.
3. A durable `step_started` event is written before a skill is invoked.
4. Built-in skills do not access the network or invoke a shell; read-only
   skills can read files accessible to the current OS account.
5. The agent never rewrites its own code. "Self-improvement" means recording
   lessons and facts in memory, not self-modification.
6. The default HMAC key is persisted in `.ala_key` in the data directory;
   on POSIX it is created with mode `0600`. An environment key must remain
   stable to verify an existing audit log.
