# Contributing to RecoveryTwin AI

Thanks for your interest! RecoveryTwin is a small, deterministic codebase, so a first contribution is very approachable.

## Set up

```bash
git clone https://github.com/shariquefaizi94-beep/RecoveryTwin-AI.git
cd RecoveryTwin-AI
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e '.[test]'
python -m unittest discover -v     # all tests should pass
recoverytwin serve                 # http://127.0.0.1:8080
```

## Where things live

| Path | What it does |
|---|---|
| `recoverytwin/domain.py` | Incidents, candidate plans, runbook documents and tenant-scoped retrieval |
| `recoverytwin/simulator.py` | The 12-tick counterfactual workload model |
| `recoverytwin/policy.py` | The independent safety, data-integrity and SLO gate |
| `recoverytwin/engine.py` | Ranks plans and assembles evidence |
| `recoverytwin/service.py`, `api.py` | One-use confirmation service and FastAPI app |
| `recoverytwin/web/` | The interactive workbench (plain HTML, CSS and JS) |
| `recoverytwin/bedrock.py` | Optional Amazon Bedrock Converse suggestion adapter |
| `tests/` | Unit and API tests |

## Good first contributions

### Add an incident scenario

1. Add an `Incident(...)` to `INCIDENTS` in `recoverytwin/domain.py` with a starting `State`, four candidate `Plan`s (include at least one safe plan and one unsafe or prohibited plan) and the runbook document IDs it may use.
2. If it needs new guidance, add a trusted `Document` to `DOCS`.
3. Add a test in `tests/test_recovery.py` asserting which plan is recommended and which plans are blocked.
4. Run `recoverytwin evaluate --incident <your-id>` and check the result in the workbench.

Ideas: a hot Kafka partition, a slow PostgreSQL replica, a stuck consumer-group rebalance, a Redis memory-eviction spike.

### Other ideas

- New checks in the policy gate (with tests for both pass and block cases)
- Workbench improvements: accessibility, new chart metrics, mobile layout
- Documentation, examples and clearer error messages

## Ground rules

- **Keep it simulation-only.** No real shell, Kubernetes, SQL or cloud actions; plans stay in the strict catalog.
- **Keep it deterministic.** The same input must produce the same result so tests and audits are reproducible.
- **Be honest in numbers.** Results are synthetic model outputs; don't present them as production measurements.
- Every behaviour change needs a test, and `python -m unittest discover -v` must pass.

## Pull requests

1. Fork the repository and create a branch (`feat/hot-partition-incident`).
2. Make your change with tests.
3. Open a pull request describing the problem, the change and how you tested it.

For larger changes, please open an [issue](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/issues) first so we can agree on the approach. Security issues: see [SECURITY.md](SECURITY.md).
