"""Deterministic workload model; not a calibrated production emulator."""
from dataclasses import asdict, replace
from math import ceil

from .domain import State, Plan

TICKS = 12
SLO = {"latency_ms": 300, "error_bps": 100, "lag": 80, "connection_pressure_pct": 90, "dropped": 0}


def apply_plan(state, plan):
    changes = dict(plan.changes)
    # Model the data loss, rather than treating a reset backlog as success.
    if "backlog" in changes:
        changes["dropped"] = state.dropped + max(0, state.backlog - changes["backlog"])
    return replace(state, **changes)


def sample(state):
    pressure = ceil(100 * state.replicas * state.pool_size / state.db_limit)
    capacity = max(1, int(state.db_capacity * min(1, 90 / max(pressure, 1)) ** 2))
    api_db = ceil(state.api_rate * (100 - state.cache_hit) / 100)
    consumer = min(state.replicas * 50, max(0, capacity - api_db))
    latency = ceil(90 + 100 * api_db / capacity + 4 * max(0, pressure - 80)
                   + 4 * max(0, api_db - capacity))
    errors = min(10000, 25 * max(0, pressure - 90) + 20 * max(0, api_db - capacity))
    return {"latency_ms": latency, "error_bps": errors, "lag": state.backlog,
            "connection_pressure_pct": pressure, "dropped": state.dropped,
            "consumer_capacity": consumer, "cache_hit_pct": state.cache_hit}


def simulate(state, plan=None):
    current = apply_plan(state, plan) if plan is not None else state
    timeline = [{"tick": 0, **sample(current)}]
    for tick in range(1, TICKS + 1):
        capacity = timeline[-1]["consumer_capacity"]
        current = replace(current, backlog=max(0, current.backlog + current.incoming - capacity))
        timeline.append({"tick": tick, **sample(current)})
    final = timeline[-1]
    violations = [name for name, bound in SLO.items() if final[name] > bound]
    # Check preservation across all observed ticks; final-state SLOs are separate.
    if any(t["dropped"] for t in timeline) and "dropped" not in violations:
        violations.append("dropped")
    return {"timeline": timeline, "final": final, "violations": violations,
            "slo_pass": not violations, "final_state": asdict(current)}
