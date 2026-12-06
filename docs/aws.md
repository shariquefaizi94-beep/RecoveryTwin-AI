# AWS integration plan and local Floci experiment

RecoveryTwin currently implements a Bedrock Runtime Converse adapter and a
local Floci 2.6.0 integration workflow. The fixture is deterministic, not a model
and not an AWS cloud. No real AWS resources are deployed.

```bash
pip install '.[aws]'
docker compose -f infra/floci/compose.yaml up -d
python scripts/floci_check.py
docker compose -f infra/floci/compose.yaml down -v
```

The Compose stack binds Floci to loopback, uses dummy credentials and directs
the proxy to its own test fixture. One deliberately prohibited suggestion
is blocked, while two safe suggestions can pass the local quality/safety
gate. Neither grants execution authority.

Live Bedrock inference is opt-in (potential charges, sends synthetic scenario
and approved public runbooks to the model):
```bash
recoverytwin bedrock-suggest --incident db-saturation --model-id YOUR_ENABLED_MODEL_ID --region us-east-1 --allow-aws
```
Use a least-privilege role scoped to the permitted model, region, budget and
tenant data. The default local dashboard does not issue AWS requests.

## Proposed target architecture — not deployed

| AWS competency | Target design |
|---|---|
| AgentCore Runtime/Identity | Deploy constrained planner with workload identity |
| Bedrock Knowledge Bases | Tenant-filtered versioned retrieval corpus |
| Step Functions | Durable recovery workflows and independent approval |
| EKS, MSK, RDS, ElastiCache | Isolated replicated workloads and controlled fault injection |
| KMS, S3 | Asymmetric signing and protected evidence retention |
| CloudWatch and OpenTelemetry | Independent telemetry, redaction and operational SLOs |

References: [Bedrock Converse](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html),
[Floci Bedrock Runtime](https://floci.io/floci/services/bedrock-runtime/).
