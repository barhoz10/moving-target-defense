# GENER.NET
### The Self-Evolving Internet
**MVP PRD | v1.2**

## 1. Objective

Convert an existing website into a fully regenerated, dynamically defended application that learns from autonomous attacks.

**Core Flow:**

**CONVERT → DEPLOY → ATTACK → EVOLVE → VERIFY**

## 2. Core Features

**CONVERT — Full-Stack Migration**
- Input: PHP source code + database.
- Automatically generate React frontend + FastAPI backend.
- Preserve functionality, users, authentication, and data.
- Validate conversion using Playwright and API tests.
- Generate independently deployable Docker services.
- Report unsupported functionality and conversion failures.

**RUNTIME — Dynamic Execution**
- Run interchangeable, verified application implementations.
- Rotate execution environments without interrupting users.
- Generate honeypots, honeytokens, and deceptive APIs.
- Enforce isolation, scoped permissions, and optional Proof of Work.
- Keep user identity and persistent data independent of runtime generations.

**ATTACK & EVOLVE**
- Claude Code attacks the application in an isolated test environment.
- Persistent attacker memory across attack rounds.
- Collect attack telemetry and propose new defense configurations.
- Automatically test candidate improvements.
- Deploy successful candidates with rollback support.

**PROVE — Cryptographic Evolution**
- SHA-256 hashes for application versions and evidence.
- Ed25519 signatures for verified evolution records.
- Append-only evidence ledger.
- Signed reports for defined defense-testing windows.

## 3. Infrastructure & Server Requirements

### Recommended Hardware

Sizing assumes one small PHP application, 2–3 runtime variants, one conversion job, and one autonomous attack agent.

| Component | vCPU | RAM | Storage |
|---|---:|---:|---:|
| Converter + AI Build Workers | 8 | 24–32 GB | 100 GB SSD |
| Runtime + Gateway + Database | 4 | 8–16 GB | 60 GB SSD |
| Attack Lab + Verification | 8 | 16–32 GB | 80 GB SSD |

### Single-Server MVP

**Recommended:**
- **16 vCPU**
- **64 GB RAM**
- **250 GB NVMe SSD**
- Ubuntu 24.04 LTS
- Docker Engine + Docker Compose
- Stable internet connection
- Public IP or HTTPS tunnel for demo access

**Minimum development setup:** 8 vCPU / 32 GB RAM / 120 GB SSD, running conversion and attack experiments sequentially.

**GPU: Not required.** AI code generation and Claude Code use external model APIs.

These are initial capacity estimates, not benchmarked requirements.

For adversarial testing, the attack laboratory must run inside a separate VM with restricted networking and no access to production secrets. Docker isolation alone is not sufficient for executing potentially compromised workloads.

## 4. Access Layer — Architecture Gateway

The converted architecture must remain accessible to users, developers, and external applications.

### A. Public Application Gateway

Expose the generated application through standard HTTPS.

```text
        USER / BROWSER / API CLIENT
                    |
                HTTPS :443
                    |
            GENER.NET GATEWAY
                    |
          ┌─────────┴─────────┐
          ▼                   ▼
     REACT FRONTEND       API ROUTER
                              |
                         ACTIVE RUNTIME
                              |
                         DATA BROKER
                              |
                          POSTGRES
```

**Requirements:**
- Custom domains and automatic TLS.
- Stable public URLs and backward-compatible APIs.
- Session continuity during environment rotation.
- Routing between runtime generations.
- Zero-downtime switching and rollback.
- WebSocket support when required.

### B. Architecture Management API

Provide a documented REST API for controlling and inspecting the system.

| Endpoint | Function |
|---|---|
| `POST /v1/convert` | Import and convert source |
| `POST /v1/deploy` | Deploy converted application |
| `GET /v1/architecture` | Inspect deployed components and connections |
| `GET /v1/generations` | List runtime versions |
| `POST /v1/rotate` | Activate a verified runtime generation |
| `POST /v1/rollback` | Restore previous generation |
| `POST /v1/attack-test` | Run authorized security experiments |
| `GET /v1/proofs` | Retrieve signed evolution evidence |

All management endpoints require authentication and authorization and must remain inaccessible to public application users.

### C. Architecture Inspector

A simple web dashboard showing:

- Current frontend, backend, database, and gateway.
- Active runtime generation.
- Exposed routes and service connections.
- Enabled defensive mechanisms.
- Conversion status and errors.
- Attack telemetry and evolution history.
- Deployment, rotation, and rollback controls.

The Architecture Inspector must expose the deployment structure without revealing honeypot locations, signing keys, or sensitive security policies to ordinary users.

## 5. Technology Stack

| Layer | Technology |
|---|---|
| Converter | Python + AI Coding Agent |
| Generated Frontend | React + Vite |
| Generated Backend | FastAPI |
| Gateway | Nginx |
| Database | PostgreSQL |
| Containers | Docker Compose |
| Attack Agent | Claude Code |
| Browser Testing | Playwright |
| Evolution Engine | Python + LLM-assisted candidates |
| Cryptography | SHA-256 + Ed25519 |
| Dashboard | Streamlit |
| Management Interface | REST API + OpenAPI |

## 6. Acceptance Criteria

The MVP is complete when:

1. An existing small PHP website is converted into an independent full-stack application.
2. Supported functionality works without the original PHP runtime.
3. The converted application is accessible through HTTPS with stable user sessions.
4. The Architecture Inspector displays the actual deployed services.
5. At least two verified runtime implementations can be switched without losing persistent state.
6. Claude Code performs repeatable attacks with persistent memory.
7. The evolution engine generates, validates, and activates an improved defensive configuration.
8. A signed report demonstrates what changed and the measured security outcome.
9. Conversion and runtime operate on the specified MVP infrastructure.

**Research targets:** At least 2× attacker cost amplification and 50% lower attack success under equal testing budgets, while keeping additional median latency below 20%.

These targets must be experimentally validated.

---

### Definition of Done

**One repository. One installer. One dashboard.**

The system accepts an existing website, converts its full stack, deploys it, exposes it through a stable gateway, evolves its defensive execution, and measures the result against autonomous AI attackers.

**GENER.NET — The Internet That Evolves.**
