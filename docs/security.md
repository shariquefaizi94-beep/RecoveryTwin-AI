# Security and threat model

## Scope

Local synthetic simulation only; no Kubernetes, database, Kafka, production AWS
or other operational write authority. Never use this application as a production
authorization service. The fixed reviewer value denotes local explicit
confirmation in a single-user sandbox, not authenticated real human identity.
Loopback binding and TrustedHostMiddleware are defense in depth, not
authentication or tenant isolation in a hostile environment.

## Independent controls

1. Model output selects only a trusted plan ID with a rationale and authorized
   citation IDs. No raw commands or plan parameters are interpreted.
2. Retrieval filters on tenant, trusted catalog and scenario document IDs.
   This is a simple configured allowlist, not a learned prompt-injection detector.
3. Data-loss actions and SLO violations cannot get confirmation tokens.
4. Confirmations are tied to one server-owned session and eligible plan,
   have a 60-second lifetime, are held as token hashes and consumed under a
   process lock before simulated execution. Requests for a different plan/run,
   wrong/expired token or concurrent replay fail closed.
5. Recompute simulation and separately verify TraceProof scope, approval and
   sequence before returning a verified result. TraceProof's audit is evidence
   validation, not a production runtime enforcement guarantee.
6. Metrics have fixed names and no dynamic identifiers, payloads or tokens.
   An optional paired integration exercises HMAC attestation of synthetic traces.
7. Optional live Bedrock requests require explicit opt-in. Floci endpoint is
   restricted to explicit loopback HTTP; the server never accepts model URLs.
8. The dashboard and API send a strict same-origin Content Security Policy with no
   inline code. The single exception is the self-contained Archify architecture
   page (`/assets/architecture.html`), which needs inline script and style; it gets
   its own policy with `default-src 'none'` and `connect-src 'none'`, so it cannot
   load remote code or make network requests.

## Deliberately excluded

Production IAM/ABAC policy enforcement, authenticated interactive reviewers,
persistent tamper-resistant evidence storage, multi-process token state,
TLS, request quotas, independent rollback, secret rotation and production
network isolation are requirements for a future deployment. If considering
real systems, treat model input, tool results, documents and logs as untrusted;
never allow the model to approve its own write. Validate every proposed change
against separately controlled policies and a preflight snapshot.
