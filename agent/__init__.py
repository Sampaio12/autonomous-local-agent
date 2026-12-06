"""Autonomous Local Agent — a safe, local, self-improving agent.

Stdlib-only Python. The agent follows a strict loop:

    propose -> human approval (for mutating actions) -> execute
    -> evaluate -> learn (record a lesson) -> audit (HMAC chain)

Nothing mutating runs without explicit human approval, nothing is
sent to the network, and every action is recorded in a tamper-evident
HMAC-SHA256 audit log. Fail-closed: any audit or approval failure
stops the run.
"""

__version__ = "0.1.0"
__author__ = "Marcelo Sampaio"
