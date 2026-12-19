# MediCore MEME — Libre CMMS Engineering Design Specification

**Status:** Design baseline (not production implementation)  
**Target:** A user-owned fork of `BetterBiomed/libre-cmms`  
**Reference:** `MediCore_MEME_Software_Engineering_AR.pdf`  
**Design rule:** Extend Libre CMMS in place. Do not replace its runtime, database, authentication, permissions, audit trail, or existing workflows.

## 1. Architecture decision record

### ADR-001 — Keep the Libre-native stack
- Runtime: the Node.js version required by the current Libre release.
- Server: existing Node.js HTTP server and REST API.
- Database: existing SQLite database and migration/initialization approach.
- Client: existing dependency-free HTML/CSS/JavaScript single-page application.
- Deployment: on-premise Windows support remains a release requirement.
- No React/Django/PostgreSQL rewrite in MEME v1.0. Reconsider only through a separately approved architecture decision after a real deployment need is demonstrated.

### ADR-002 — Reuse Libre capabilities
Reuse existing facilities, departments, models, assets, work orders, PM schedules, procedures, test runs, inventory/QR scanning, notifications, attachments, users/roles, reports and audit log. Do not create parallel copies of these concepts.

### ADR-003 — AI is advisory
AI may summarize records and produce explainable recommendations. It must not autonomously change asset status, close work orders, alter PM schedules, issue purchase orders, modify inventory, or declare equipment clinically safe. Human review is mandatory.

## 2. Scope and release boundaries

### MEME v1.0
1. Equipment identity and department-aware asset profile.
2. Daily Biomedical Rounds with auditable checklist results.
3. Rules-based alerts linked to existing notifications and work orders.
4. MEME dashboard and operational reports.
5. Arabic/English UI foundation, including RTL/LTR layout.
6. Explainable AI recommendation interface in shadow/advisory mode, initially disabled unless explicitly configured.

### Not in v1.0
- Patient records, diagnosis, treatment, or other clinical workflows.
- Autonomous device control or connection to device control interfaces.
- Automatic purchase approval or financial transactions.
- Cloud dependency for core local operation.
- Replacement of Libre's authentication or permission model.

## 3. Existing Libre capabilities to preserve

The current Libre repository already defines generic entities and screens through `server/schema.js`, uses SQLite through `server/db.js`, routes requests through `server/server.js`, and places domain rules in `server/lib/*.js`. Its API documents generic entity CRUD and specialized workflows. The inventory module already handles QR/asset scans and inventory flags.

Before implementation on the fork, re-check the exact upstream base commit and inspect the complete current versions of these files. Do not assume line numbers or internal helper signatures from this design document.

## 4. Logical data model proposal

The following is a logical proposal, not final SQL. Confirm naming, required fields, timestamp conventions, foreign-key policy, schema initialization, and deletion behavior against the fork before writing migrations.

### 4.1 `meme_rounds`
- `id` — primary key.
- `round_number` — unique human-readable identifier.
- `facility_id`, `department_id` — references to existing organization entities.
- `round_date` — local operational date.
- `status` — Draft | In Progress | Completed | Cancelled.
- `started_at`, `completed_at`.
- `started_by_user_id`, `completed_by_user_id`.
- `notes`, `created_at`, `updated_at`.

### 4.2 `meme_round_items`
- `id`, `round_id`, `asset_id` — references to round and existing asset.
- `scanned_code`, `room_at_check`.
- `result` — Operational | Needs Attention | Out of Service | Not Located | Not Checked.
- `checklist_json` — validated structured checklist answers, not arbitrary executable content.
- `observations`, `action_required`.
- `checked_at`, `checked_by_user_id`.
- `linked_work_order_id` — optional link to existing work order.
- Unique constraint should prevent duplicate active check entries for the same asset in one round unless an explicit re-check workflow is supported.

### 4.3 `meme_ai_recommendations`
- `id`, `asset_id` (nullable only for department/system-level recommendations).
- `recommendation_type`, `severity`, `title`, `explanation`.
- `evidence_json` — source record identifiers and concise evidence excerpts/metrics.
- `model_or_rule_version`, `generated_at`, `confidence` (nullable if not calibrated).
- `status` — Pending Review | Accepted | Rejected | Superseded.
- `reviewed_by_user_id`, `reviewed_at`, `review_note`.
- `linked_work_order_id` — only populated after an authorized human action.

### 4.4 Asset identity
Do not silently change existing `assets.asset_tag` generation or QR behavior. First assess whether a separate `medicore_id` field is needed. If added, it must be unique, immutable after assignment, generated transactionally, and never reuse retired identifiers. Existing asset tags and printed labels must continue to resolve.

## 5. Business rules

### Daily round lifecycle
1. Authorized staff create a round for a facility/department and date.
2. Only assets belonging to the selected department are offered by default; cross-department assets must be clearly flagged rather than silently reassigned.
3. QR scan resolves the existing asset record using Libre's established scan behavior.
4. A scan records who checked the asset, when, the observed room, result and checklist answers.
5. `Out of Service` or `Needs Attention` does not automatically overwrite the official asset status unless the user confirms an authorized workflow.
6. A corrective work order may be created through the existing work-order workflow; the round item stores the resulting work-order reference.
7. Completing a round requires a summary and records the completing user/time.
8. Cancelled rounds remain auditable; records are not hard-deleted.

### Checklist design
Checklist templates must be configurable by equipment category, versioned, and contain explicit pass/fail/not-applicable options. A checklist response must retain the template version used at the time of inspection. Do not hard-code ventilator checks as universal checks for every device.

### Alert rules
- A rule must define its trigger, severity, evidence, recipient roles, deduplication key and expiry/review behavior.
- Reuse Libre notifications where suitable.
- Avoid alert storms: deduplicate repeated alerts for the same asset/rule until acknowledged or the underlying condition changes.
- An alert is not proof of device failure; label it as a finding requiring technical review.

## 6. API proposal

Exact routes and payload validation must follow existing server conventions after code review. Proposed routes:

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/meme/rounds` | List rounds with facility/department/date/status filters |
| POST | `/api/meme/rounds` | Create a round |
| GET | `/api/meme/rounds/:id` | Round details and items |
| POST | `/api/meme/rounds/:id/start` | Start round |
| POST | `/api/meme/rounds/:id/scan` | Resolve asset and record check |
| PUT | `/api/meme/round-items/:id` | Update a permitted check result |
| POST | `/api/meme/rounds/:id/complete` | Complete round |
| POST | `/api/meme/rounds/:id/cancel` | Cancel with reason |
| GET | `/api/meme/ai/recommendations` | List advisory recommendations |
| POST | `/api/meme/ai/recommendations/:id/review` | Accept/reject with human review |

All mutating routes must use the existing authentication and CSRF protections, role checks, input validation, transaction patterns and audit logging. Do not expose a generic unauthenticated AI endpoint.

## 7. Permission matrix (initial proposal)

| Action | Admin | Supervisor | Technician | Viewer / Requester |
|---|---:|---:|---:|---:|
| View rounds and results | Yes | Yes | Yes | Read-only according to existing role policy |
| Create/start round | Yes | Yes | Yes, if assigned/authorized | No |
| Record scan/check | Yes | Yes | Yes | No |
| Complete/cancel round | Yes | Yes | Policy-controlled | No |
| Review AI recommendation | Yes | Yes | No by default | No |
| Configure templates/rules | Yes | Yes | No | No |

Final permissions must align with Libre's actual role conventions and entity permission enforcement. Never rely on hiding a button as authorization.

## 8. UI/UX specification

Add MEME navigation without removing or renaming existing Libre navigation:
- MEME Overview
- Daily Rounds
- Round History
- Biomedical Alerts
- AI Recommendations
- MEME Reports

Round workflow screens:
1. Department/date selection.
2. Round checklist and asset scan.
3. Asset result card with status, room, last maintenance summary and open work orders.
4. Check result and observations.
5. Review and complete summary.

Responsive design is required for phones used during ward rounds. Preserve Libre's visual conventions and accessible controls. Add a language selector only after a complete translation inventory is prepared. RTL must be implemented structurally (layout direction, alignment, icons and navigation), not by reversing text alone.

## 9. File-level implementation map

| Area | Expected files | Work |
|---|---|---|
| Entity definitions | `server/schema.js` | Add only entities/fields approved after schema review |
| DB initialization | `server/db.js` | Add safe, idempotent schema changes using Libre's migration conventions |
| Domain logic | New `server/lib/meme-rounds.js`; possibly `server/lib/meme-ai.js` | Lifecycle, validation, scanning orchestration, review rules |
| HTTP integration | `server/server.js` | Register authenticated routes using existing helpers |
| Client | `public/js/app.js` | Navigation, views, scan/check forms, review actions |
| Styles | `public/css/app.css` | Responsive round UI and RTL-safe styles |
| Tests | New `test/meme-rounds.test.js`; AI tests if AI module is enabled | API, role, lifecycle, duplicate scan, audit and regression tests |
| API docs | `docs/API.md` | Document stable routes and payloads |
| User docs | `docs/MEDICORE_MEME_USER_GUIDE.md` | Workflow and deployment instructions |

This is a target map. Confirm actual exports, route dispatch structure and test helpers before editing.

## 10. Migration, compatibility and safety

- Take a verified backup before schema changes.
- Schema changes must be idempotent and safe when the app starts more than once.
- Preserve all existing Libre tables and records.
- Do not rename or drop existing columns in v1.0.
- Add indexes for foreign keys and common round filters.
- Use transactions for round creation, scan recording and linked work-order creation.
- Validate every referenced facility, department, asset and user on the server.
- Enforce foreign-key and ownership rules consistent with the existing database.
- Attachments must use the existing safe upload/storage path; never trust a client-supplied filesystem path.
- Log create/update/review/cancel/complete actions in the existing audit log.
- Avoid storing patient-identifiable or clinical data in MEME.

## 11. Test and acceptance criteria

### Automated tests
1. Fresh database starts and existing Libre tests pass.
2. Existing database upgrades without data loss.
3. Round creation rejects invalid facility/department references.
4. Unauthorized roles receive 401/403 as appropriate.
5. QR scan resolves an existing asset without creating a duplicate asset.
6. Duplicate scan behavior is deterministic and documented.
7. A round item records user, timestamp, result and checklist version.
8. Completing/cancelling a round follows the lifecycle and is audited.
9. Linked work order uses existing Libre workflow and permissions.
10. AI recommendation cannot mutate assets/work orders without an authorized human action.
11. Arabic/English strings and RTL layout are checked in browser/manual acceptance.
12. Windows startup, backup and restore are verified.

### Manual acceptance
- Technician can complete a department round using a phone on the local network.
- A supervisor can review findings and trace every finding to its asset and evidence.
- A device flagged during a round can be followed into an existing work order.
- Existing inventory scans, QR labels, work orders, PM, reports and login still work.
- No Internet connection is required for the core local round workflow.

## 12. Delivery sequence

**Milestone 0 — Fork and baseline**
- Create a fork of `BetterBiomed/libre-cmms` under the project owner's GitHub account.
- Record upstream commit SHA and license notices.
- Run the upstream test suite unchanged.
- Review schema initialization, route dispatch, CRUD hooks, permissions, audit and frontend navigation.

**Milestone 1 — Daily Rounds vertical slice**
- Implement one complete path: create round → scan asset → record checklist/result → view round history.
- Add migrations and tests with no AI dependency.

**Milestone 2 — Work-order integration and dashboard**
- Link findings to existing work orders.
- Add round metrics and notifications.

**Milestone 3 — Arabic/English and mobile**
- Complete translation inventory, RTL/LTR behavior and phone workflow tests.

**Milestone 4 — AI advisory**
- Start with deterministic transparent rules and shadow mode.
- Add model-based assistance only after evidence quality, privacy, audit and human review controls are verified.

**Milestone 5 — Windows deployment and release**
- Backup/restore, upgrade test, security review, operator guide and release checklist.

## 13. Open engineering gates

Do not start production code until these are verified on the user's fork:
1. The fork is based on the intended Libre upstream commit.
2. The current schema initialization and upgrade mechanism are understood.
3. Existing role/permission helpers and audit functions are identified.
4. Existing scan route and QR behavior are traced end-to-end.
5. Baseline tests pass on the fork.

## 14. Repository and licensing note

Libre CMMS files identify the project as AGPL-3.0-or-later. Preserve upstream copyright and license notices in modified files, include required license/source notices for distributed derivatives, and review AGPL obligations before distributing or hosting a modified version.

---
**Implementation status:** This document is a design specification only. It does not claim that runtime code, database migrations, AI features or UI changes have been implemented.
