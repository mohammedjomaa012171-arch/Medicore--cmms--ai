# MediCore AI Development Workflow — GPT + Claude

**Status:** workflow proposal for human-supervised development. This document does not install, connect, or authorize either AI provider, and it does not change application runtime behaviour.

## 1. Purpose

Use two independent AI assistants to improve review quality while keeping the repository owner in control. GPT and Claude are development tools; neither is a trusted autonomous maintainer. They must not merge changes, deploy releases, alter production data, or approve their own work.

## 2. Recommended responsibilities

### Claude — implementation assistant

Use Claude Code (or Claude's GitHub-connected workflow, where available) for bounded implementation tasks:

- inspect the current repository and identify the exact files involved;
- implement one scoped change on a dedicated feature branch;
- preserve the current Python/SQLite and Windows-friendly MVP unless an approved architecture decision changes it;
- add or update automated tests and documentation;
- report changed files, design choices, commands run, test output, and known limitations;
- open a pull request; never merge it.

Claude must not invent test results, claim that a physical device/camera was tested when it was not, or introduce paid services/dependencies without explicit approval.

### GPT — independent reviewer and technical planner

Use GPT separately from the implementation session to:

- inspect the issue, diff, tests, and relevant architecture documents;
- look for security, authorization, data-integrity, privacy, accessibility, and backward-compatibility risks;
- check whether tests actually cover the acceptance criteria;
- identify unsupported claims, hidden dependencies, and scope creep;
- return findings ranked as blocker / high / medium / low, with file and line references;
- recommend changes or a follow-up task, not merge the PR.

GPT should review the actual diff and test evidence, not merely Claude's summary.

### Repository owner — final authority

The owner decides scope, accepts trade-offs, reviews both reports, checks CI, and explicitly merges only after all release gates pass.

## 3. Standard change sequence

1. Create a GitHub issue with purpose, non-goals, acceptance criteria, and risk level.
2. Assign one bounded implementation task to Claude on a branch from the latest `main`.
3. Require Claude to add regression tests and open a PR against `main`.
4. Wait for GitHub Actions. Record the exact workflow run and commit SHA.
5. Ask GPT to review the PR diff, issue, relevant source files, and CI evidence independently.
6. If GPT finds issues, ask Claude to fix them on the same PR branch; rerun CI and repeat the review.
7. Perform human review. Verify the PR head SHA has not changed since review.
8. Merge only when all mandatory checks and approvals are satisfied. Prefer squash merge for a small, self-contained change.
9. After merge, verify the deployed/local application and keep a rollback path.

Do not have both assistants edit the same branch or files concurrently. Do not let either assistant approve or merge its own changes.

## 4. Required pull-request checklist

- [ ] Scope matches the issue; no unrelated refactor.
- [ ] Existing workflows and API contracts remain compatible, or changes are explicitly documented.
- [ ] Server-side authentication and authorization are tested for allowed and denied roles.
- [ ] Department-level data isolation is tested where relevant.
- [ ] CSRF, input validation, output encoding, and audit logging are considered for affected routes.
- [ ] Database changes are additive, migrated, backed up, and have a rollback/recovery plan.
- [ ] Tests cover success, failure, unauthorized access, boundary cases, and regressions.
- [ ] Windows setup and operation remain supported.
- [ ] No secrets, patient data, or unnecessary personal data are committed or sent to external AI services.
- [ ] No mandatory paid API, subscription, or external runtime dependency is introduced without owner approval.
- [ ] CI passes on the supported Python matrix and JavaScript syntax checks.
- [ ] Manual-only checks (camera, QR printer, hospital network, backup restore) are clearly labelled as not yet performed until actually verified.
- [ ] GPT review findings are resolved or explicitly accepted by the owner.
- [ ] Human owner approves the final diff and exact head commit.

## 5. Copy-ready implementation prompt for Claude

> Work only on the GitHub issue assigned to you and a dedicated branch based on the latest main. First inspect the repository, README, technical audit, AI architecture, relevant routes, tests, and current git diff. Do not assume planned features are implemented. Preserve existing functionality and the Windows-friendly Python/SQLite MVP. Do not introduce paid APIs, subscriptions, patient-data processing, clinical features, or unrelated dependencies. Implement the smallest complete change, add regression and authorization tests, run the documented checks, and open a PR against main. Do not merge. In your final report list the exact commit SHA, files changed, commands and test outputs, CI run links, manual tests not performed, risks, and rollback considerations. Never claim an unperformed test passed.

## 6. Copy-ready independent review prompt for GPT

> Act as an independent senior reviewer of this MediCore CMMS pull request. Read the issue, full PR diff, relevant source files, README, security/technical audit, AI architecture, and actual CI results. Do not rely only on the implementer's summary. Look for correctness bugs, authorization/department-isolation failures, CSRF or session weaknesses, data loss/migration risks, privacy leaks, Windows compatibility regressions, accessibility issues, missing tests, unnecessary paid dependencies, and scope creep. Return findings first, ranked blocker/high/medium/low, with exact file and line references and concrete fixes. Separate confirmed defects from questions and optional improvements. State which checks passed and which physical/manual checks remain unverified. Do not approve or merge the PR.

## 7. MediCore-specific guardrails

- MediCore is a biomedical equipment maintenance CMMS, not an HIS or clinical decision system.
- Do not enter patient-identifiable or clinical data into the CMMS or external AI prompts.
- Current rule-based risk indicators must not be described as predictive machine learning or calibrated failure probabilities.
- AI recommendations remain advisory, evidence-linked, explainable, and subject to biomedical-engineer review.
- No autonomous equipment shutdown, work-order closure, purchase, stock adjustment, or clinical decision.
- Keep core maintenance operations available locally without an internet connection. External AI is optional and must never be required for core CMMS operation.
- Validate every proposed AI model on verified maintenance data before describing it as predictive.

## 8. Current baseline and known limits

The repository README describes a Python/SQLite CMMS MVP with equipment, work orders, inventory, QR workflows, roles, audit events, and rule-based maintenance indicators. The AI architecture document is a phased proposal; predictive ML and an external AI runtime are not currently established by those documents. Treat the current code and passing CI as the source of truth for every task.

This workflow is a development control, not a security certification, regulatory approval, or proof that Claude/GPT are connected to GitHub. Provider access, account permissions, privacy terms, and any GitHub app installation must be configured separately by the repository owner.
