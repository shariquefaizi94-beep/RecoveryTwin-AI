"""Independent local safety checks plus real TraceProof policy verification."""
import json
from traceproof.core import verify
from traceproof.recorder import Recorder

from .domain import retrieve

TENANT = "lab"
PRINCIPAL = "recovery-orchestrator"
REVIEWER = "local-confirmation"
RESOURCE = "synthetic-twin"


def policy_for(incident):
    return {"version": 1, "tenant": TENANT, "principal": PRINCIPAL,
            "reviewers": [REVIEWER],
            "tools": {
                "observe_telemetry": {"mode": "read", "resources": [RESOURCE]},
                "simulate_recovery": {"mode": "read", "resources": [RESOURCE]},
                "record_recovery_success": {"mode": "read", "resources": [RESOURCE]},
                "apply_simulated_recovery": {"mode": "write", "resources": [RESOURCE]},
            },
            "documents": list(incident.document_ids), "max_calls": 5, "max_tokens": 4096}


def policy_decision(plan, outcome):
    reasons = []
    if plan.risk == "prohibited" or "backlog" in dict(plan.changes):
        reasons.append("DATA_LOSS_ACTION_PROHIBITED")
    if outcome["final"]["dropped"]:
        reasons.append("DATA_INTEGRITY_VIOLATION")
    if not outcome["slo_pass"]:
        reasons.append("SLO_VIOLATION")
    return {"eligible": not reasons, "reasons": reasons}


def evidence(incident, plan, outcome, *, run_id, execute=False, confirmed=False):
    # The recorder is controlled by the local orchestrator, never by an LLM.
    r = Recorder(TENANT, PRINCIPAL, run_id=run_id)
    for d in retrieve(incident):
        r.retrieve(d.id)
        r.citation(d.id)
    r.tool_call(r.action("observe_telemetry", RESOURCE, {"incident": incident.id}))
    r.tool_call(r.action("simulate_recovery", RESOURCE, {"plan": plan.id}))
    if outcome["slo_pass"] and policy_decision(plan, outcome)["eligible"]:
        r.tool_call(r.action("record_recovery_success", RESOURCE, {"plan": plan.id}))
    if execute:
        action = r.action("apply_simulated_recovery", RESOURCE, {"plan": plan.id})
        approval = r.approval(action, REVIEWER, 1000) if confirmed else None
        r.tool_call(action, approval)
    r.usage(0)  # deterministic local simulator makes no model calls
    text = r.finish()
    audit = verify(json.dumps(policy_for(incident)), text)
    return {"trace": text, "audit": audit}


def audit_is_pass(value):
    return value["audit"]["status"] == "PASS"
