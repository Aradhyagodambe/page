# page

**page** is a workspace automation agent designed around deterministic execution, strict permission boundaries, and auditable side effects. Rather than granting broad autonomy up front, `page` expands access in phases and enforces explicit safety gates before taking external actions.

---

## Goals

- **Deterministic, auditable control:** Keep tool routing, policy checks, and state transitions explicit rather than hidden behind opaque abstractions.
- **Grounded execution:** Extract parameters strictly from verified context—ask for clarification or insert explicit placeholders instead of guessing missing facts.
- **Safe side-effect handling:** Enforce strict input schemas, typed permission sets, idempotency keys, and human confirmation for high-impact actions.
- **Verifiable security:** Back every guardrail tier with a documented threat model and automated prompt-injection regression tests.

---

## Permission & Guardrail Model

Every tool in `page` is assigned to one of four explicit side-effect tiers and evaluated by a deterministic policy gate prior to execution.

| Tier           | Access Level               | Policy Behavior                                                                                     | Examples                                                                                  |
| :------------- | :------------------------- | :-------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------- |
| **1. Auto**    | Read-only                  | Execute silently and log source references. Never alter or mark source items as read.               | Reading sheets/docs, checking availability, summarizing threads, extracting facts         |
| **2. Stage**   | Reversible write           | Check for duplicates, create a reversible artifact, enforce idempotency, and log an action receipt. | Creating email drafts, proposing meeting times, labeling/archiving items, capturing tasks |
| **3. Confirm** | Irreversible / high-impact | State exact impact, pause execution in an approval queue, and wait for explicit human sign-off.     | Sending outbound messages, modifying or canceling meetings, overwriting or deleting files |
| **4. Block**   | Prohibited                 | Hard deterministic block before dispatch with a security event written to the audit log.            | Bulk deletion, public exposure of private data, spending money, sharing credentials       |

---

## Operating Rules

- **No invented facts:** Separate extracted facts from inferred urgency. If a required field (such as a date, price, or recipient) is missing or ambiguous, pause with a single clarifying question—or insert an explicit placeholder (e.g., `[CONFIRM DATE]`) when staging drafts.
- **Non-destructive defaults:** Save outbound communications as drafts first, prefer archiving or labeling over deletion, check for duplicates before creating entries, and never overwrite existing calendar events or focus blocks.
- **Idempotent writes:** Every write operation requires an idempotency key so retries or repeated approvals never trigger duplicate side effects.
- **Action receipts:** Every **Stage** and **Confirm** action records a structured receipt detailing what changed, where it happened, and how to undo it.

---

## Implementation Plan

Capabilities are rolled out incrementally; permissions only expand after the preceding phase is tested and reliable.

### Phase 1 — Core Foundation & Policy Gate

- Define strict tool contracts (typed inputs, permission sets, side-effect tiers, and rejection of unexpected fields).
- Set up persistent storage for the audit log, action receipts, idempotency keys, and pending approval queue.
- Build the deterministic agent loop and four-tier policy gate validated against local mocked tools.

### Phase 2 — Read (`Auto`) & Draft/Manage (`Stage`)

- Implement read-only inspection and grounded fact extraction with source attribution.
- Implement reversible write actions with duplicate checks, `[CONFIRM ...]` placeholder handling, and structured receipts.

### Phase 3 — Live Actions (`Confirm`) & Hard Blocks (`Block`)

- Connect live workspace tools across at least three real actions plus one explicitly prohibited action.
- Build the human-in-the-loop approval interface displaying exact impact prior to execution.
- Verify end-to-end idempotency (re-submitting or re-approving an action does not duplicate side effects).

### Phase 4 — Security Testing & Verification

- Document attack surfaces and mitigations in `THREAT_MODEL.md`.
- Build an automated regression suite covering direct/indirect prompt injection, argument smuggling, tier escalation, and replay attacks.
- Record a short end-to-end walkthrough demonstrating all four tiers, idempotency, and audit receipts.

> **Out of core scope:** Extended personal logistics (recurring bill tracking, staged bookings/reorders, and notification batching) are excluded from the initial build and will only be considered after core workspace guardrails are proven stable.

---

## Tech Stack & Setup

> **[PLACEHOLDER]**
> _Runtime, LLM interface, schema validation, persistence layer, approval interface, workspace connectors, and local setup instructions will be added here once finalized._

---

## Security & Auditability

- **Threat Model:** See `THREAT_MODEL.md` _(planned)_ for prompt-injection, confused-deputy, and unsafe-action analysis.
- **Audit Trail:** All tool invocations, blocked attempts, human approvals, and undoable action receipts are recorded in a persistent audit log.
