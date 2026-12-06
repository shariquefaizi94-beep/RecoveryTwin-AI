# Changelog

All notable changes to RecoveryTwin AI are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-06

First public release: a verification-first laboratory that proves an AI-suggested
incident fix is safe before anyone touches production.

### Added

- **Counterfactual recovery simulator**: a deterministic 12-tick workload model that
  compares four candidate plans per incident against a no-action baseline.
- **Three reproducible incidents**: PostgreSQL saturation, Kafka consumer lag and a
  Redis cache-miss storm.
- **Independent safety and SLO gate**: blocks data-loss actions (including every
  offset reset), dropped messages and SLO breaches, separately from the audit gate.
- **One-use confirmation tokens**: short-lived, context-bound, issued only for an
  eligible plan, with concurrent replay rejection.
- **Tenant-scoped trusted runbook retrieval** that excludes seeded poisoned and
  cross-tenant documents.
- **TraceProof audit** of every decision (`traceproof-agent-audit` 0.2.0) and an
  **AgentDelta** paired regression contract for safe and unsafe planner configurations.
- **Interactive FastAPI workbench** (`recoverytwin serve`), a CLI
  (`recoverytwin evaluate`, `recoverytwin bedrock-suggest`) and a read-only static
  dashboard export.
- **Optional Amazon Bedrock adapter** (Converse API) whose suggestions are treated as
  untrusted and validated against the action catalog, with a no-cost Floci fixture test.
- **Prometheus metrics** at `/api/metrics` with low-cardinality labels.
- **Container image** published to GitHub Container Registry.
- **Interactive Archify architecture page** in the workbench and the public demo, with
  every component linked to its source; served under its own isolated, no-network
  Content Security Policy.
- **Public read-only demo** on GitHub Pages, redeployed on every push to `main`.
- Documentation: architecture (with an animated diagram), security model, AWS guide,
  roadmap and contributing guide.

### Known limitations

- All results are synthetic model outputs, not measured production performance.
- No live AWS deployment, model benchmarking, Kubernetes cluster or real
  queue/database is included; nothing writes to a production system.

[Unreleased]: https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/shariquefaizi94-beep/RecoveryTwin-AI/releases/tag/v0.1.0
