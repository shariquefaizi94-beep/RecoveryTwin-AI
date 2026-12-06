"""Bounded, one-use local confirmation state machine. No external write authority."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from threading import Lock
from dataclasses import dataclass

from .domain import CATALOG
from .engine import evaluate
from .simulator import simulate
from .policy import evidence, policy_decision


class Conflict(ValueError):
    pass


@dataclass
class Session:
    result: dict
    expires: float
    status: str = "evaluated"
    plan_id: str | None = None
    token_digest: bytes | None = None
    token_deadline: float = 0


class RecoveryService:
    def __init__(self, *, clock=time.monotonic, capacity=128, ttl=900, approval_ttl=60):
        self._lock = Lock()
        self._sessions: dict[str, Session] = {}
        self._clock = clock
        self._capacity = capacity
        self._ttl = ttl
        self._approval_ttl = approval_ttl
        self._counts = {"evaluations": 0, "confirmations": 0, "executions": 0, "rejected": 0}

    def _prune(self):
        now = self._clock()
        for run_id in list(self._sessions):
            if self._sessions[run_id].expires <= now:
                del self._sessions[run_id]

    def _session(self, run_id):
        self._prune()
        if run_id not in self._sessions:
            self._counts["rejected"] += 1
            raise Conflict("evaluation does not exist or has expired")
        return self._sessions[run_id]

    def start(self, incident_id):
        result = evaluate(incident_id)
        with self._lock:
            self._prune()
            if len(self._sessions) >= self._capacity:
                raise Conflict("local evaluation capacity reached; retry after expiry")
            self._sessions[result["run_id"]] = Session(result, self._clock() + self._ttl)
            self._counts["evaluations"] += 1
        # Caller cannot mutate the server-owned plan eligibility.
        import copy
        return copy.deepcopy(result)

    def approve(self, run_id, plan_id, confirm):
        with self._lock:
            s = self._session(run_id)
            eligible = next((p for p in s.result["plans"] if p["plan"]["id"] == plan_id and p["gate"]["eligible"]), None)
            if confirm is not True or s.status != "evaluated" or eligible is None:
                self._counts["rejected"] += 1
                raise Conflict("confirmation denied: plan not eligible or evaluation already used")
            token = secrets.token_urlsafe(32)
            s.token_digest = hashlib.sha256(token.encode("ascii")).digest()
            s.plan_id = plan_id
            s.status = "approved"
            s.token_deadline = min(s.expires, self._clock() + self._approval_ttl)
            self._counts["confirmations"] += 1
            return {"run_id": run_id, "plan_id": plan_id, "token": token,
                    "expires_in_seconds": max(0, int(s.token_deadline - self._clock())),
                    "scope": "simulation-only local confirmation"}

    def execute(self, run_id, plan_id, token):
        with self._lock:
            s = self._session(run_id)
            supplied = hashlib.sha256(token.encode("utf-8")).digest()
            if (s.status != "approved" or s.plan_id != plan_id or s.token_digest is None
                    or self._clock() >= s.token_deadline or not hmac.compare_digest(supplied, s.token_digest)):
                self._counts["rejected"] += 1
                raise Conflict("confirmation unavailable, mismatched, expired or consumed")
            # Consume before performing even the simulated side effect. Concurrent replays fail.
            s.status = "consumed"
            s.token_digest = None
            incident_id = s.result["incident"]["id"]
        inc = CATALOG[incident_id]
        p = next(x for x in inc.plans if x.id == plan_id)
        outcome = simulate(inc.state, p)
        if not policy_decision(p, outcome)["eligible"]:
            raise Conflict("recovery no longer eligible")
        proof = evidence(inc, p, outcome, run_id=f"{run_id}-confirmed", execute=True, confirmed=True)
        if proof["audit"]["status"] != "PASS":
            raise Conflict("independent trace audit failed")
        with self._lock:
            self._counts["executions"] += 1
        return {"decision": "SIMULATED_RECOVERY_VERIFIED", "run_id": run_id, "plan_id": plan_id,
                "final": outcome["final"], "audit": proof["audit"], "trace": proof["trace"],
                "trace_sha256": hashlib.sha256(proof["trace"].encode()).hexdigest(),
                "mode": "synthetic-simulation-only", "external_actions": 0}

    def metrics(self):
        with self._lock:
            self._prune()
            values = self._counts.copy()
            sessions = len(self._sessions)
        # Fixed names, no request payloads, tokens, or identifier labels.
        result = "".join(f"# TYPE recoverytwin_{k}_total counter\nrecoverytwin_{k}_total {v}\n" for k, v in values.items())
        return result + f"# TYPE recoverytwin_active_sessions gauge\nrecoverytwin_active_sessions {sessions}\n"
