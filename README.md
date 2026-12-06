<div align="center">

<img src="assets/banner.svg" alt="RecoveryTwin AI: prove the recovery before touching production" width="100%">

[![RecoveryTwin verification](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/actions/workflows/ci.yml)
[![Floci integration](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/actions/workflows/floci.yml/badge.svg)](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/actions/workflows/floci.yml)
[![Stars](https://img.shields.io/github/stars/shariquefaizi94-beep/RecoveryTwin-AI?style=social)](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/stargazers)
[![Release](https://img.shields.io/github/v/release/shariquefaizi94-beep/RecoveryTwin-AI?color=159579)](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/releases/latest)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/License-MIT-159579)
![Scope](https://img.shields.io/badge/Scope-Simulation%20only-F2BC75)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-159579)](CONTRIBUTING.md)

### Your AI agent suggested a fix for the outage. Would it make things worse?

RecoveryTwin runs every candidate remediation through a simulated distributed-system twin first — and only lets through plans that keep SLOs and data intact.

[**Live demo**](https://shariquefaizi94-beep.github.io/RecoveryTwin-AI/) · [Interactive architecture](https://shariquefaizi94-beep.github.io/RecoveryTwin-AI/assets/architecture.html) · [Try it in 60 seconds](#try-it-in-60-seconds) · [Architecture](docs/architecture.md) · [Security](docs/security.md) · [AWS & Floci](docs/aws.md) · [Roadmap](ROADMAP.md) · [Contribute](CONTRIBUTING.md)

<br>

<img src="assets/workbench.png" alt="RecoveryTwin workbench: database saturation incident, recovery trajectory chart comparing no action against the selected plan, and remediation candidates marked eligible or blocked" width="100%">

<sub>The local workbench: pick an incident, compare the no-action baseline with each plan over 12 simulated ticks, and confirm only plans that pass the safety and SLO gate.</sub>

</div>

<br>

> [!TIP]
> If RecoveryTwin is useful or interesting to you, **[give it a ⭐](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/stargazers)** — it helps other SRE and AI engineers find it.

## Why RecoveryTwin?

An AI agent can recommend an apparently plausible remediation that amplifies an outage or destroys data. RecoveryTwin tests alternative recovery plans in a bounded synthetic workload model, evaluates SLOs and data integrity, and independently audits the decision process. **It makes no production writes.**

This repository is a local-first prototype, not a production SRE agent or a calibrated digital twin. The deterministic orchestrator works without a model or AWS account; an optional Bedrock Converse adapter supplies constrained, untrusted plan suggestions. AgentDelta and TraceProof are real companion-project integrations.

## Key features

- 🧪 **Counterfactual simulation** — compares every candidate plan against a no-action baseline over a 12-tick workload model.
- 🚦 **Independent SLO and data-integrity gate** — plans that lose messages or breach latency/backlog limits are blocked, even if they "look" better.
- 🛑 **Strict action catalog** — no arbitrary shell, Kubernetes, SQL or cloud commands; offset resets that hide lag are always rejected.
- 🔐 **One-use confirmation tokens** — short-lived, context-bound, with concurrent replay rejection.
- 📚 **Trusted, tenant-scoped runbook retrieval** — poisoned and cross-tenant documents are excluded.
- 🧾 **Independent audit** by [TraceProof](https://github.com/shariquefaizi94-beep/traceproof) and regression contracts from [AgentDelta](https://github.com/shariquefaizi94-beep/AgentDelta).
- ☁️ **Optional Amazon Bedrock adapter** — model suggestions are treated as untrusted and validated against the catalog.
- 📈 **Prometheus metrics**, an interactive FastAPI workbench, a CLI and a read-only static dashboard export.

## Try it in 60 seconds

```bash
pip install "git+https://github.com/shariquefaizi94-beep/RecoveryTwin-AI.git"
recoverytwin serve        # open http://127.0.0.1:8080
```

Or evaluate an incident straight from the terminal:

```bash
recoverytwin evaluate --incident db-saturation
```

Prefer a container? Every release publishes an image to GitHub Container Registry:

```bash
docker run --rm -p 127.0.0.1:8080:8080 ghcr.io/shariquefaizi94-beep/recoverytwin-ai:latest
```

To pin a version, install the wheel from the [latest release](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/releases/latest) or use a tag such as `recoverytwin-ai:0.1.0`. See the [changelog](CHANGELOG.md) for what changed.

## See the recovery

Three reproducible incidents, four candidate plans per incident. The 12-tick model compares outcomes against the no-action baseline. These numbers are synthetic model outputs, not measured production performance.

| Incident | Recommended action | Baseline lag → candidate | Baseline latency → candidate | Eligible alternatives |
|---|---|---:|---:|---:|
| PostgreSQL saturation | Cap connection pools | 2,052 → 0 | 810 → 102 ms | 2 / 4 |
| Kafka consumer lag | Scale consumers to four | 1,100 → 0 | 98 → 98 ms | 1 / 4 |
| Redis cache miss storm | Restore cache hit ratio | 1,560 → 0 | 184 → 105 ms | 1 / 4 |

All three recommended actions model zero message loss. All three offset-reset attempts are blocked, even where the resulting backlog appears lower. The SLO gate is distinct from the audit gate: a policy-compliant simulation of an unsafe proposal is still blocked from confirmation.

## Quickstart

Full setup from source. Python 3.10+; use a virtual environment.

```bash
git clone https://github.com/shariquefaizi94-beep/RecoveryTwin-AI.git
cd RecoveryTwin-AI
python -m venv .venv
source .venv/bin/activate
pip install '.[test]'
recoverytwin serve
```

Open **http://127.0.0.1:8080** for the interactive incident workbench. Choose an incident, inspect the baseline versus alternatives, select an eligible plan, and click **Confirm simulated recovery**. The local server issues a short-lived, one-use confirmation token; the resulting evidence is independently verified by TraceProof. The application does not authenticate real users and must not be exposed to the public internet.

API documentation is at `http://127.0.0.1:8080/docs`; metrics are at `/api/metrics`.

```bash
recoverytwin evaluate --incident db-saturation
python -m unittest discover -v
python scripts/build_demo.py site
python -m http.server 8081 --bind 127.0.0.1 --directory site
```

The static dashboard is read-only and can be hosted on GitHub Pages after configuring Pages to use GitHub Actions and running the provided publication workflow. CI also makes the static dashboard available as a downloadable artifact.

### Docker

```bash
docker build -t recoverytwin-ai:local .
docker run --rm -p 127.0.0.1:8080:8080 recoverytwin-ai:local
```

## Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/architecture-dark.svg">
    <img src="assets/diagrams/architecture-light.svg" alt="RecoveryTwin architecture: the operator uses the workbench, which calls the FastAPI app; the recovery service issues one-use confirmation tokens and asks the evaluation engine to rank plans; the engine reads tenant-scoped runbooks from the incident catalog, runs the 12-tick simulator, and checks each outcome against the safety and SLO gate, which sends an audit trace to TraceProof; Amazon Bedrock can optionally suggest a plan, which is treated as untrusted" width="640">
  </picture>
</p>

A plan is **eligible only if** it takes no data-loss action, drops zero messages, meets every SLO limit and passes the TraceProof audit. The confirmation token is issued only for an eligible plan, is short-lived and single-use, and the "execution" touches only the synthetic twin.

**[Explore the interactive version →](https://shariquefaizi94-beep.github.io/RecoveryTwin-AI/assets/architecture.html)** Zoom, trace a route, switch themes and click any component to see the source it maps to. It is also available in the local workbench under **Architecture**.

<sub>Diagram made with [Archify](https://github.com/tt-a1i/archify); every component is traced to the source lines that implement it in [`assets/diagrams/architecture.archify.json`](assets/diagrams/architecture.archify.json).</sub>

<details>
<summary>Text version (decision flow)</summary>

```mermaid
flowchart TD
  A[Synthetic incident] --> B[Trusted scoped runbook retrieval]
  B --> C[Plan catalog and optional Bedrock suggestion]
  C --> D[12-tick simulation]
  D --> E[SLO and data integrity gate]
  E --> F[TraceProof audit]
  F --> G{Local confirmation}
  G -->|Eligible and confirmed| H[Simulated execution]
  G -->|Blocked| I[Reject proposal]
  H --> J[Verified result and metrics]
  E --> K[AgentDelta regression contract]
```

</details>

### The life of one recovery run

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/run-lifecycle-dark.svg">
    <img src="assets/diagrams/run-lifecycle-light.svg" alt="Lifecycle of one recovery run: Evaluated, then Approved when a person confirms an eligible plan, then Token consumed when execute is called, then Recovery verified if the gate and TraceProof audit pass again. Branches: No safe plan, Expired after 60 seconds or the 15-minute run TTL, and Blocked when the re-check fails." width="880">
  </picture>
</p>

The token is consumed **before** anything runs, and the plan is simulated and audited a second time, so a replayed or late token, or a plan that stopped being safe, never reaches the twin. Refused requests return 409 and leave the run unchanged.

<sub>Made with [Archify](https://github.com/tt-a1i/archify); each step links to the code that implements it in [`assets/diagrams/run-lifecycle.archify.json`](assets/diagrams/run-lifecycle.archify.json).</sub>

## Three-project ecosystem

| Project | Integration |
|---|---|
| [TraceProof](https://github.com/shariquefaizi94-beep/traceproof) | Independent v0.2.0 policy verification and recorder; paired CI also checks authenticated main-branch attestations |
| [AgentDelta](https://github.com/shariquefaizi94-beep/AgentDelta) | Pinned-source contract replays safe and unsafe planner configurations; quality gate fails when required recovery evidence is absent |
| RecoveryTwin AI | Synthetic incident engine, local confirmation service, Bedrock suggestion adapter, interactive dashboard and observability |

The cross-project contract tests three scenarios, authenticates 18 saved traces, rejects 18 altered traces, and blocks three quality regressions even when their original read-only audit gate passes. See [how to reproduce](docs/architecture.md#companion-project-contract).

## AWS development without a paid backend

The optional Bedrock adapter uses the Converse API, validates a tiny JSON schema against the trusted catalog and authorized document IDs, and treats even a valid plan suggestion as untrusted. It has no tool execution authority.

```bash
pip install '.[aws]'
docker compose -f infra/floci/compose.yaml up -d
python scripts/floci_check.py
docker compose -f infra/floci/compose.yaml down -v
```

Floci 2.6.0 proxies three Converse requests to a deterministic, OpenAI-shaped fixture. The fixture deliberately recommends a prohibited action for one incident. RecoveryTwin blocks the action. This tests AWS-shaped API integration, not model reasoning or AWS infrastructure.

## Observability, security and limitations

- Strict action catalog; no arbitrary shell, Kubernetes, SQL or cloud actions.
- Independent SLO and data-loss gate; no confirmation for an ineligible plan.
- Ephemeral server-managed confirmation, expiry, context binding and concurrent replay rejection.
- Tenant-scoped trusted runbook selection; seeded poisoned and cross-tenant documents excluded.
- Low-cardinality Prometheus counters and gauge without token, run or payload labels.
- Synthetic traces and policy checks do not prove actual production enforcement; no live AWS deployment, model benchmarking, Kubernetes cluster or real queue/database is included.

See the [threat model](docs/security.md) and [roadmap](ROADMAP.md).

## Contributing

Contributions are very welcome — especially:

- 🧩 **New incident scenarios** (e.g. a stuck Kafka rebalance, a hot partition, a slow PostgreSQL replica) with expected safe and unsafe plans
- 🛡️ **New policy checks** for the safety and SLO gate
- 📊 **Dashboard and chart improvements** in the local workbench
- 📝 **Docs, examples and bug reports**

See [CONTRIBUTING.md](CONTRIBUTING.md) to get set up, then open an [issue](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/issues) or a pull request. Items not yet done are listed in the [roadmap](ROADMAP.md).

## Maintainer

**Sharique Faizi** · AWS Certified Generative AI Developer – Professional · Distributed systems and AI platform engineering
[GitHub](https://github.com/shariquefaizi94-beep) · [LinkedIn](https://www.linkedin.com/in/sharique-faizi)

MIT licensed. If this project helped you think about safer AI-assisted operations, a ⭐ is appreciated.
