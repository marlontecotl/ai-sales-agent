<div align="center">
<img src="assets/header.svg" alt="ai-sales-agent" width="100%">
</div>

## Overview

A multi-tenant WhatsApp sales agent for **a network of pre-owned-car dealerships in the Mexico City metro area** (hundreds of vehicles across multiple branches). One FastAPI deployment serves many dealerships at near-zero marginal cost per tenant: it answers inventory questions, qualifies leads, estimates financing, books showroom appointments, and escalates to a human — all inside the customer's own WhatsApp thread.

## The problem

Used-car dealerships lose leads in the gap between "customer messages at 11pm" and "a rep replies tomorrow." The buyer has already messaged three other lots. The commercial goal was a 24/7 agent that behaves like a good junior salesperson — warm, local, concise — while staying safe enough to put in front of real customers and defensible enough to satisfy Mexican data-protection law. The engineering constraints were unusual for an MVP: it had to be **multi-tenant from day one** (the product sells to many dealerships, not one), **cheap to run**, and shipped with a real security and compliance posture, not a promise to add one later.

## Approach & architecture

A single stateless FastAPI service receives WhatsApp webhooks, runs an OpenAI tool-calling loop against per-tenant data, and replies in the same chat. Conversation state lives in Postgres and is rebuilt from the database at the start of every turn — the app holds no session memory, so any instance can serve any turn. Tenants are isolated by a `tenant_id` column in one shared Postgres, an explicitly-chosen trade-off (ADR-005) that keeps the cost of onboarding a new dealership close to zero.

```mermaid
flowchart LR
    subgraph external[External]
        C[End customer<br/>WhatsApp]
        WA[WhatsApp gateway]
        LLM[OpenAI API<br/>gpt-4o-mini]
    end

    subgraph platform[Single deployment]
        API[FastAPI<br/>webhook · chat · health]
        ENG[Agent engine<br/>tool-calling loop, max 5]
        TOOLS[4 tools<br/>search · finance · book · escalate]
        OBS[Observability<br/>JSON logs · Sentry]
        DB[(PostgreSQL<br/>multi-tenant · tenant_id)]
    end

    REP[Dealership sales rep]

    C -->|message| WA -->|webhook /:tenant| API
    API --> ENG
    ENG <-->|tool_choice=auto| LLM
    ENG <--> TOOLS
    TOOLS <--> DB
    API -->|reply| WA -->|deliver| C
    API -.->|structured logs| OBS
    ENG -->|escalate| REP
```

The turn is a bounded loop: reconstruct history → call the model with a per-tenant system prompt and the tool schema → dispatch any tool calls → feed results back → return the final text. A hard cap of **5 iterations** prevents runaway token loops, and everything is persisted to the database *before* any external call, so a mid-turn provider failure never loses context.

## Key engineering

The interesting parts are the failure and abuse cases, not the happy path.

| Area | What it does |
|---|---|
| **Guardrails** | Tools are the only path to data or actions — the model cannot invent inventory or discounts. Financing is a bounded estimate (validated inputs, sensible rate band), never a quotable price. A dedicated **STRIDE threat model** enumerates prompt-injection, cross-tenant disclosure, and token-exhaustion vectors with current vs. planned mitigations. |
| **Reliability** | Every external dependency sits behind an integration adapter with explicit timeouts, exponential-backoff retries (`tenacity`), and a graceful fallback. If OpenAI or the WhatsApp gateway errors, the customer gets a warm human-handoff message — **never a 500 or a stack trace**. |
| **Multi-tenant safety** | Every business query filters by `tenant_id`; a standing regression test asserts one tenant cannot read another's inventory. Isolation is treated as a load-bearing invariant, documented in an ADR and guarded in CI. |
| **Compliance built-in** | An **LFPDPPP** (Mexican data-protection) checklist, a data-classification doc, ARCO-rights handling, and a retention/minimization policy (anonymize closed conversations, no PII in logs, `send_default_pii=False` in Sentry) — completed before the first pilot, not after. |
| **Deterministic tests** | The OpenAI client is mocked; the suite runs against in-memory SQLite. **46 tests pass in ~0.6s** with zero API cost and no flakiness, covering tools, engine, API, seed data, and observability. |
| **AI-assisted SDLC governance** | Two tiers of `CLAUDE.md` context encode non-negotiable rules (no client-site scraping, no committed secrets, tenant-aware queries only, Alembic over `create_all`, a strict checklist for adding a tool) so AI-generated changes stay inside the guardrails. Decisions are captured as Nygard-style ADRs; CI enforces `ruff` + `pytest`; commits follow Conventional Commits with a protected `main`. |

## Tech

- **API / runtime:** Python 3.11, FastAPI, Pydantic v2, Uvicorn
- **Data:** PostgreSQL 16, SQLAlchemy 2.0 ORM, Alembic (migrations)
- **LLM:** OpenAI SDK, `gpt-4o-mini` tool-calling (provider-agnostic engine planned)
- **Messaging:** WhatsApp via gateway; `httpx` + `tenacity` integration adapter
- **Ops:** Docker, Railway, health checks, structured JSON logging, optional Sentry
- **Quality:** `pytest` (46 tests, mocked LLM), `ruff` lint/format, GitHub Actions CI

## What I owned / built

I designed and built the whole system solo, end to end.

- **Architecture:** the stateless-per-turn agent engine, the single-Postgres multi-tenant model, and the persist-before-external-call invariant — each written up in an architecture doc with component, sequence, and ER diagrams.
- **Agent:** the bounded tool-calling loop and the four tools (inventory search, financing estimate, appointment booking, human escalation), with a strict contract for adding new ones (schema + dispatcher + test, always).
- **Reliability & security:** the integration adapter pattern, graceful LLM/gateway fallbacks, the STRIDE threat model, and the LFPDPPP compliance checklist and data-classification docs.
- **Delivery discipline:** the test suite, the `ruff` + `pytest` CI pipeline, the ADR log, and the `CLAUDE.md` governance that keeps AI-assisted contributions on-spec.
- **A deliberate clean-room rewrite:** I started this repo fresh rather than dragging ~130 files of debt from a sibling codebase, porting only what was proven and vendible.

## Impact

Framed honestly as an early-stage, pilot-ready build:

| Outcome | Detail |
|---|---|
| **Near-zero marginal cost per tenant** | One deployment serves N dealerships; onboarding a new tenant is data, not infrastructure. |
| **Pilot-ready in a small, tight codebase** | ~1,450 LOC of application + scripts, 5 core tables, 4 agent tools — deliberately minimal. |
| **CI you can trust** | 46 deterministic tests, ~0.6s, LLM fully mocked; lint + tests gate every PR. |
| **Compliance posture before launch** | Threat model, data classification, and Mexican data-protection checklist done up front — a differentiator when selling to cautious SMB owners. |
| **Designed for low latency** | Sub-5s p95 per turn as an explicit design target, with the LLM as the only synchronous hop on the critical path. |

## Relevance to a Lead AI Automation Engineer (fintech)

- **AI Safety / Responsible AI** — STRIDE threat model + a Mexican data-protection (LFPDPPP, a GDPR analog) compliance checklist, completed before launch.
- **AI-assisted SDLC** — the repo is governed by an AI-assisted development harness (CLAUDE.md rules, checklists, ADRs) — exactly the 'AI for the SDLC' theme the role centers on.
- **Guardrails & human-in-the-loop** — bounded tool-calling loop, tool-only data access, graceful human escalation.
- **Software rigor** — ADRs, Conventional Commits, protected main, deterministic mocked tests, CI.

## Run it locally

The **full source is in this repo**. Tests mock the LLM and use in-memory SQLite — no keys or external services needed:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pytest                       # 46 tests, ~0.6s, LLM fully mocked

# run the API against a local demo tenant:
python scripts/init_db.py && python scripts/seed_demo_data.py --tenant demo --n 25
uvicorn app.api.main:app --reload
```

## What's in this repo

| Path | |
|---|---|
| `app/agent` | bounded tool-calling engine + the 4 tools |
| `app/api` | FastAPI service — webhook · chat · health |
| `app/db` | SQLAlchemy 2.0 models + session (multi-tenant by `tenant_id`) |
| `app/integrations` | messaging-gateway adapter (timeouts, retries, fallback) |
| `docs/adr` | 6 architecture decision records |
| `docs` | architecture, API spec, runbook, onboarding |
| `tests` | 46 deterministic tests (LLM mocked, SQLite) |
| `CLAUDE.md` | the AI-assisted-SDLC governance harness |

<sub>Real, running source — <b>sanitized for public release</b>: no client/company names, no secrets or credentials (verified with gitleaks); a client-specific scraper and go-to-market docs were removed. Owned by me.</sub>
