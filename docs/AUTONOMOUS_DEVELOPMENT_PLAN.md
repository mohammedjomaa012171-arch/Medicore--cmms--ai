# MediCore CMMS AI — Autonomous Development Roadmap

**Purpose:** Give a coding agent a durable, ordered backlog so it can work through the project without asking the owner to approve every small implementation choice.

**Current repository baseline (verified from README and source-review document):** Python standard-library HTTP application, static bilingual UI, SQLite persistence, equipment register, PM/CM work orders, spare-parts stock, downtime reports, four roles, signed sessions, CSRF, audit events, and rule-based PM due advisories. No external AI model or predictive ML is currently implemented.

## Non-negotiable feature-preservation gate
Before each implementation increment, record the existing functions and public interfaces affected by the change. Preserve all of them. No existing screen, button/action, API route, role, permission, report, QR function, data field, table, test, or documented workflow may be removed, hidden, renamed, or silently changed. Use additive extensions and backward-compatible migrations. Inspect open PR branches as part of the baseline: PR #10 currently contains department-scoped authorization, QR print-request/approval/SVG workflows, and explainable maintenance-risk indicators; these must not be lost or overwritten. A change is not ready for review until regression tests demonstrate that prior workflows still work.

## Autonomous execution policy
- The agent should select and complete the next safe, independent task, run checks, update this file, and continue within each available execution window.
- Use bounded runs and durable checkpoints, not an infinite workflow loop.
- Open a focused pull request for each coherent feature group. Do not merge changes that fail CI or have unresolved security regressions.
- Routine implementation choices are delegated to the agent when consistent with repository requirements.
- Stop and request owner approval only for: destructive data/schema actions without a safe migration; production deployment or publication; adding paid services or external API spend; changing licensing; exposing sensitive data; weakening authentication/authorization; or enabling AI to take consequential actions without human review.
- If an external AI API is proposed, keep it optional and disabled by default. Never assume a key exists. Document the exact secret name and setup steps; never print or commit secret values.

## Product requirements
1. Windows-first deployment and installation; do not add Linux-only deployment assumptions.
2. Arabic and English interfaces with correct RTL/LTR behaviour.
3. Core asset, work-order, inventory, and history workflows must remain available on a local network without internet.
4. Asset QR codes must resolve to stable asset records. Add a shared label-printing station workflow and auditable print requests (requester, department, timestamp, quantity, approval/status). Support durable label stock appropriate for cleaning and disinfection.
5. Roles and permissions must be enforced by API handlers and tested for every protected route.
6. AI is maintenance-only decision support. It must cite the CMMS evidence used, state uncertainty/limitations, and require authorized human review for consequential actions.
7. Preserve maintenance history and auditability; never silently delete assets, work orders, inventory movements, or audit records.

## Ordered backlog

### P0 — Establish correctness and safety
- [ ] Inspect all routes and build a route/role permission matrix.
- [ ] Expand authorization tests to cover every route and each role, including negative cases.
- [ ] Add validation tests for malformed JSON, missing fields, oversized values, invalid IDs, and database failures.
- [ ] Review session expiry, logout, cookie flags, secret handling, CSRF, and password policy; implement safe improvements with tests.
- [ ] Add database backup/restore instructions and a tested backup/restore utility suitable for Windows.
- [ ] Add migration/versioning strategy before any schema expansion.
- [ ] Add bounded pagination for growing asset, work-order, inventory, and audit lists.

### P1 — Complete practical CMMS workflows
- [ ] Asset lifecycle: edit, retire/decommission with history preserved, attachments/documents metadata, and search/filter.
- [ ] Work orders: assignment, priority, status lifecycle, failure mode/cause/action/outcome fields, timestamps, technician notes, and full history.
- [ ] Preventive maintenance: configurable schedules, due/overdue view, completion evidence, and audit trail.
- [ ] Inventory: stock movement ledger, minimum/reorder levels, suppliers, part compatibility, and audited adjustments.
- [ ] QR: generate/download/print labels, stable asset URL/identifier, bulk generation, print request queue, approval, and shared-station printing.
- [ ] Reports: equipment availability/downtime, PM compliance, repeat faults, workload, and inventory consumption.
- [ ] Notifications: in-app alerts for due/overdue PM and pending approvals; keep email/SMS optional.

### P2 — Usability and deployment
- [ ] Review all screens on phone and desktop; improve responsive layouts and accessible controls.
- [ ] Verify Arabic RTL and English LTR for every screen, form, table, modal, and print layout.
- [ ] Provide Windows setup/start/backup/restore/update scripts and a clear operator guide.
- [ ] Add structured logs, health endpoint, safe configuration validation, and operational diagnostics.
- [ ] Document LAN deployment, TLS reverse proxy requirements, backups, restore drills, upgrades, and account administration.
- [ ] Add CI checks for tests, syntax, dependency/security scanning where applicable, and build/package validation.

### P3 — MediCore AI (maintenance-only)
- [ ] Define standardized equipment taxonomy and fault / failure / repair codes.
- [ ] Add an explainable recommendation service behind a feature flag.
- [ ] Persist recommendation evidence, method/version, limitations, generated time, and review status.
- [ ] Add engineer accept/reject/defer workflow with permissions and audit trail.
- [ ] Add maintenance-history summaries, repeat-fault analytics, downtime analysis, and spare-parts insights using transparent methods first.
- [ ] Add an optional model adapter only after data quality, privacy, cost, offline behaviour, and evaluation are addressed.
- [ ] Validate any predictive model against representative historical maintenance outcomes before showing predictive claims.

### P4 — Release readiness
- [ ] Run complete automated tests on supported Python versions and Windows.
- [ ] Perform independent security review and threat modelling.
- [ ] Test backup/restore, upgrade/migration, concurrent users, and recovery.
- [ ] Complete hospital operational, privacy, security, and applicable regulatory review.
- [ ] Produce versioned release notes, installation package, administrator guide, and biomedical engineer guide.
- [ ] Mark production readiness only after evidence for every required gate is recorded.

## Progress log

### Bootstrap
- [x] Repository located: `mohammedjomaa012171-arch/Medicore--cmms--ai`, default branch `main`.
- [x] Existing README, technical audit, AI architecture proposal, tests folder, and CI workflow inspected.
- [x] Autonomous agent guidance added in `AGENTS.md` and `.github/copilot-instructions.md`.
- [x] This durable roadmap created.
- [ ] No autonomous coding runtime has been activated by these instruction files alone.
- [ ] No tests have been run as part of this bootstrap change.

### GitHub Issue chat integration
- [x] Identified that the original GitHub Models provider was retired on July 30, 2026; no recent workflow runs were available.
- [x] Hardened the existing Issue-comment workflow with authorized-user checks, bot-loop prevention, duplicate markers, bounded context/request handling, request timeout, safe failures, and read-only repository context.
- [x] Added bilingual project identity and same-Issue comment memory with untrusted-content boundaries.
- [x] Replaced the retired provider endpoint with an Azure OpenAI deployment configuration and documented the required Actions settings.
- [x] Added focused Node.js tests and CI syntax/test steps; the new tests and existing Python suite passed locally.
- [ ] Live inference remains blocked until the repository owner provisions an Azure OpenAI chat deployment and configures `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, and `AZURE_OPENAI_API_KEY`; secret listing was unavailable to the implementation session (HTTP 403).

## Run completion report template
- Completed:
- Files changed:
- Tests executed and exact results:
- Security/data review:
- Remaining blockers:
- Next backlog item:
