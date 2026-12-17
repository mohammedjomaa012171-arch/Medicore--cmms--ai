# MediCore MEME — Integration Plan for Libre CMMS

**Status:** architecture alignment; no production code changed by this document.
**Source of truth:** `MediCore_MEME_Software_Engineering_AR.pdf`, v1.0, 18 December 2026.
**Target application:** `BetterBiomed/libre-cmms`, upstream `main`.

## 1. Critical architecture decision

The MEME specification describes a greenfield stack (React 18 + TypeScript + Vite, Repository interfaces, LocalStorage for prototype, then Django REST + PostgreSQL). Libre CMMS is already a functioning on-premise application built with Node.js 24, built-in Node modules, SQLite, server-side domain modules, and a vanilla JavaScript browser UI.

MediCore's requested implementation target is Libre CMMS. Therefore, **do not transplant the Django/React stack or create a parallel application**. Preserve Libre's runtime, database, authentication, permissions, audit trail, offline/on-premise deployment, Windows installer, and zero-dependency design. Translate the MEME requirements into Libre-native modules and contracts. This is an explicit host-platform adaptation, not a change to the MEME product requirements.

## 2. Existing Libre capabilities to reuse

The upstream README and source tree show existing support for:
- equipment lifecycle, models, locations, warranty, QR/barcode labels, CSV import;
- work orders, labor/parts costing, failure/cause/action codes, signatures and escalation;
- preventive maintenance schedules, AEM, PM generation and PM Planner;
- guided test procedures, measurements, limits, calibration traceability and approvals;
- parts, vendors, contracts, recalls, incidents, inventory mode and reporting;
- roles, audit trail, local server operation, Windows installation, backups and SQLite.

Do not duplicate these capabilities. Extend the existing screens, APIs, schema and tests.

## 3. MEME requirement mapping

| MEME v1.0 requirement | Libre-native implementation direction |
|---|---|
| Equipment register and asset identity | Extend existing asset model only for missing fields; preserve existing IDs and asset-tag conventions. |
| Six-digit department Asset ID | Add an optional MEME display identifier only after checking existing asset-tag uniqueness and import workflows. Never replace primary keys. |
| Equipment QR / deep link | Reuse existing QR/barcode and device lookup routes; add the MEME snapshot/deep-link behavior without breaking old labels. |
| Preventive/corrective maintenance | Reuse work orders, PM schedules, PM Planner and guided procedures. |
| State transitions | Centralize and validate MEME status transitions in server domain logic; reject invalid transitions with structured errors. |
| Daily rounds | Add a dedicated round/inspection workflow linked to asset, department, user, timestamp and result. |
| Alerts | Derive alerts from authoritative asset/PM/round/recall/warranty data; do not store duplicate dashboard counters. |
| Activity and audit | Extend existing audit events; keep audit history append-oriented and actor-attributed. |
| Offline / low connectivity | Preserve local on-premise Libre operation. Queue only explicitly supported client writes; use idempotency keys and visible conflict resolution if multi-client sync is introduced. |
| Arabic/English and RTL/LTR | Add complete translation keys and layout direction support in the existing UI; no hard-coded visible strings. |
| Repository boundary | Introduce small data-access/service boundaries where needed, without rewriting the existing server or moving the UI to React. |
| Production security | Enforce permissions server-side, organization/site scope where multi-hospital tenancy is implemented, safe audit, backups and restore tests. |
| AI recommendations | Start with explainable maintenance-only rules, evidence references, uncertainty and human review. Never execute work orders, change inventory or operate equipment autonomously. |

## 4. AI safety boundary

AI is an advisory assistant for biomedical engineering staff only. It must not:
- process patient identifiers, clinical notes, treatment data or patient-specific information;
- diagnose, triage or recommend clinical treatment;
- change device settings or control medical equipment;
- create, assign, close or modify work orders without an explicit authorized human action;
- adjust stock or place purchase orders autonomously;
- present a heuristic score as a calibrated probability of failure.

Every recommendation must include capability/category, asset reference, source evidence, rule/model version, generation time, uncertainty/data sufficiency, advisory-only label and human review status. Store concise reasons and evidence references, not model chain-of-thought or raw sensitive prompts.

## 5. Delivery sequence

### Gate 0 — Repository and compatibility
1. Work from a user-owned fork of `BetterBiomed/libre-cmms`; do not attempt writes to upstream without maintainer authorization.
2. Keep the upstream license and contributor requirements intact.
3. Record the exact upstream base commit and inspect schema, API, UI, permissions and tests before editing.
4. Keep the existing application bootable and all existing tests passing.

### Phase 1 — MEME foundations
1. Define and document asset/status/criticality/department contracts against the existing Libre schema.
2. Implement missing MEME asset fields and department-scoped identifiers with migration and collision tests.
3. Add status transition domain functions and unit tests.
4. Implement round/inspection records and server-side authorization.
5. Derive dashboard counts and alerts from canonical records.
6. Reuse QR routes and add secure/limited snapshot behavior.

### Phase 2 — UX and operational workflows
1. Complete Arabic/English translation and RTL/LTR behavior.
2. Add mobile-first daily rounds, quick actions and accessible error states.
3. Complete label size/print/export behavior where not already supported.
4. Add offline-safe behavior only where it can be tested without corrupting concurrent updates.
5. Test the full flow: add asset → QR → inspect → report fault → work order → close → updated history/dashboard.

### Phase 3 — Explainable AI
1. Build a deterministic rules engine using maintenance history, PM compliance and verified work-order outcomes.
2. Expose read-only recommendations with evidence and data-quality warnings.
3. Add accept/reject review records and role permissions.
4. Evaluate against de-identified historical maintenance records in shadow mode.
5. Add optional local model adapters only after validation and hospital approval.

### Phase 4 — Production readiness
Security review, tenant/site isolation if required, backup/restore drills, audit integrity, Windows installation/upgrade testing, accessibility, performance and hospital biomedical engineering quality approval.

## 6. Definition of done

- Existing Libre features and API contracts remain compatible.
- Existing upstream test suite passes; new domain/API/browser tests cover each added requirement.
- Invalid status transitions are rejected and do not create audit entries as successful changes.
- Every round, work order, status change and recommendation is traceable to an authorized user.
- Arabic/English switching covers all visible UI strings and RTL/LTR layouts.
- No patient data is collected or passed to AI.
- AI output is advisory, evidence-backed and human-reviewed.
- Windows on-premise installation and offline core workflows remain functional.
- No production claim is made before security, operational and quality reviews.

## 7. Repository access note

At the time this plan was written, the connected GitHub account has read access but not push access to `BetterBiomed/libre-cmms`. The current `mohammedjomaa012171-arch/Medicore--cmms--ai` repository is a separate Python/SQLite prototype, not a fork of Libre. Actual integration commits must be made on a user-owned fork of Libre or through an upstream pull request after maintainer authorization.
