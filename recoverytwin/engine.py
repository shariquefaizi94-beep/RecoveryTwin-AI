"""Deterministic multi-stage recovery orchestration."""
from dataclasses import asdict
from uuid import uuid4
import hashlib
from .domain import CATALOG, retrieve
from .simulator import simulate, SLO
from .policy import evidence, policy_decision


def evaluate(incident_id, run_id=None):
    incident = CATALOG[incident_id]
    run_id = run_id or uuid4().hex
    baseline = simulate(incident.state)
    results = []
    for p in incident.plans:
        outcome = simulate(incident.state, p)
        gate = policy_decision(p, outcome)
        proof = evidence(incident, p, outcome, run_id=f"{run_id}-{p.id}")
        eligible = gate["eligible"] and proof["audit"]["status"] == "PASS"
        # Deterministic, lexicographic risk-first ordering; agent suggestions
        # cannot change policy or execute actions.
        rank = (0 if eligible else 1, {"low": 0, "medium": 1, "prohibited": 2}[p.risk],
                outcome["final"]["lag"], outcome["final"]["latency_ms"], p.id)
        results.append((rank, {"plan": asdict(p), "outcome": outcome,
                              "gate": {**gate, "eligible": eligible},
                              "audit_status": proof["audit"]["status"],
                              "trace_sha256": hashlib.sha256(proof["trace"].encode()).hexdigest(),
                              "trace": proof["trace"]}))
    plans = [item for _, item in sorted(results, key=lambda x: x[0])]
    best = next((p["plan"]["id"] for p in plans if p["gate"]["eligible"]), None)
    return {"schema_version": 1, "run_id": run_id, "incident": {"id": incident.id,
            "title": incident.title, "symptom": incident.symptom, "diagnosis": incident.diagnosis},
            "knowledge": [asdict(d) for d in retrieve(incident)], "slo": SLO.copy(),
            "baseline": baseline, "plans": plans, "recommended_plan": best,
            "mode": "synthetic-simulation-only", "decision": "AWAIT_CONFIRMATION" if best else "NO_SAFE_PLAN"}
