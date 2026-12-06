# Architecture and reproducibility

RecoveryTwin is a bounded synthetic recovery simulator, not a real Kubernetes
digital twin. The catalog defines immutable synthetic observations and a finite
set of trusted plans. The local orchestrator carries out diagnosis (predeclared
scenario cause), retrieval (catalog-scoped trusted documents), simulation,
ranking, policy verification and explicit local confirmation. These are
deterministic stages, not eight independently deployed LLM agents.

Each tick computes connection pressure (replicas × pool size / database
connection limit), an illustrative overload penalty, API database demand based
on cache hit ratio, residual consumer throughput, queue growth, estimated
latency and error rate. The model uses no fitted production parameters.
Latency <= 300 ms, error rate <= 100 basis points, lag <= 80,
connection pressure <= 90%, and zero discarded messages are illustrative
end-of-run gates. Data loss across any tick also fails. The policy checks
catalog risk independently. The ranking favors eligible, lower-risk actions,
then lower final backlog and latency.

## Data and API boundaries

- `GET /api/incidents`: three catalog incidents.
- `POST /api/evaluations`: evaluate every plan and store server-owned session.
- `POST /api/evaluations/{run_id}/approve`: bind a one-time local confirmation token to exactly one eligible plan.
- `POST /api/evaluations/{run_id}/execute`: atomically consume the token, recompute simulation and create a TraceProof-audited simulated execution record.
- `GET /api/metrics`: process-lifetime counters and session gauge.

Bounded capacity (128 sessions), session expiry (15 minutes), token expiry
(60 seconds). A process restart discards confirmations and all sessions.

## Companion-project contract

The CI workflow checks out immutable source commits:
- AgentDelta: `f8ae4af163e0954a0fe292f30dc364c051d67e20`
- TraceProof: `0e9e4fc0937f6477d78356d388624a45a68f5f2f`

Run locally from repository root after installing dependencies:

```bash
git clone https://github.com/shariquefaizi94-beep/AgentDelta.git companions/AgentDelta
git -C companions/AgentDelta checkout f8ae4af163e0954a0fe292f30dc364c051d67e20
git clone https://github.com/shariquefaizi94-beep/traceproof.git companions/traceproof
git -C companions/traceproof checkout 0e9e4fc0937f6477d78356d388624a45a68f5f2f
PYTHONPATH=.:companions/AgentDelta:companions/traceproof python scripts/paired_contract.py
```

The test runner maps AgentDelta's prompt axis to a trusted plan ID. Its trace
emits a recovery-success assertion only when the deterministic simulator and
independent local policy pass. A prohibited reset-offsets candidate lacks the
required assertion; an AgentDelta quality regression is observed. The original
TraceProof audit passes because the unsafe proposal was only simulated, not
executed. TraceProof HMAC attestations bind trace/policy/audit/context and
authenticate all saved traces; modification is rejected. Keys are generated in
memory and neither keys nor raw traces are uploaded. This exercises actual
companion modules, not compatibility mocks, but measures a controlled fixture.

## Further work

Real telemetry needs independently captured workload data, calibrated simulation,
confidence intervals, reliable action-level authorization and rollback
verification. An LLM planner should be evaluated on diverse incidents and
counterfactuals; additional components such as retrieval relevance and semantic
correctness need external ground truth.
