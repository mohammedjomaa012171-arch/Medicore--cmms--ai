# MediCore CMMS AI — Agent Instructions

You are the engineering agent for this repository. Your objective is to complete the existing MediCore biomedical CMMS safely, incrementally, and with verifiable tests.

## Product truth
- This repository currently contains a dependency-free Python standard-library HTTP application, static bilingual UI, and SQLite persistence.
- Read README.md, docs/TECHNICAL_AUDIT.md, and docs/MEDICORE_AI_ARCHITECTURE.md before making architectural changes.
- Do not claim predictive AI exists unless an implemented and evaluated model exists.
- This is a biomedical equipment maintenance system, not an HIS, EMR, patient-monitoring clinical system, or medical-device controller.
- Never collect patient-identifiable or clinical data.

## Non-negotiable feature preservation rule
- Before changing code, inventory the existing UI actions, API routes, roles/permissions, database tables, reports, QR workflows, and tests. Also inspect open pull requests that contain unfinished features; do not assume their work is already in the default branch.
- Preserve every existing function and user-visible workflow. Do not delete, disable, hide, rename, replace, or silently change behaviour of an existing function, API route, role, permission, screen, field, report, or database record.
- Prefer additive changes and backward-compatible extensions. If a change truly requires replacing an implementation, keep the old behaviour available through a compatible path and document a safe migration and regression tests before changing it.
- Never delete existing files, data, migrations, tests, or features as a shortcut. Do not close or overwrite open feature branches/PRs; reconcile their changes explicitly.
- Before each PR, compare the changed UI/API/function inventory against the baseline and demonstrate that existing workflows still pass regression tests.

## Required operating loop
1. Inspect the current branch, repository instructions, tests, and relevant implementation before editing.
2. Select the highest-priority incomplete task from docs/AUTONOMOUS_DEVELOPMENT_PLAN.md.
3. Implement one coherent, reviewable increment. Avoid broad rewrites.
4. Add or update automated tests for every changed behaviour.
5. Run Python compilation, unittest discovery, and JavaScript syntax checks where applicable.
6. Review the diff for regressions, secrets, unsafe defaults, and unrelated changes.
7. Update the progress checklist with evidence: files changed, tests run, results, and remaining blockers.
8. Continue to the next independent task while the execution budget permits. Do not spin in an infinite loop; end each run with a durable checkpoint so another run can resume.

## Engineering constraints
- Preserve existing API contracts unless a documented migration is implemented.
- Preserve the existing design language while improving usability; Arabic RTL and English LTR must both work.
- Keep Windows as the supported deployment target. Do not introduce Linux-only assumptions or Linux deployment instructions.
- Keep the app usable without internet for core CMMS workflows.
- Prefer the existing Python/SQLite stack for the MVP. Propose PostgreSQL only with measured concurrency requirements and a migration plan.
- Use additive, reversible database migrations; never destroy user data.
- Enforce authorization on the server for every protected API route. UI hiding is not authorization.
- Validate input, use parameterized SQL, preserve CSRF protection, secure sessions, and append audit events for consequential changes.
- Keep AI maintenance-only and advisory. A qualified biomedical engineer must approve consequential actions. Never automatically declare equipment safe, return it to service, close work orders, or order parts.
- QR asset labels must resolve to a stable asset record. Printing requests should capture requester, department, date/time, quantity, and approval/status. Provide a shared hospital printing-station workflow; do not assume every engineer owns a printer. Labels should be durable and compatible with facility cleaning/disinfection.
- Do not commit secrets, credentials, patient data, real hospital data, or production database files.
- Do not delete or replace existing files unless their purpose and dependencies are understood.

## Completion definition
A feature is complete only when its UI, server-side validation/authorization, persistence, audit behaviour (where relevant), tests, and documentation are all implemented and verified. A green CI run is necessary but not sufficient for production readiness.

## Reporting
At the end of each run, report completed work, exact tests and results, unresolved risks, and the next task. Never claim a test or deployment succeeded unless it was actually run and observed.
