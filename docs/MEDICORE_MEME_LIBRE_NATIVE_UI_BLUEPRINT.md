# MediCore MEME — Libre-Native UI/UX Blueprint

**Status:** Design specification only. No runtime code has been changed by this document.

## 1. Product decision

MediCore MEME is an extension and branded specialization of Libre CMMS. Libre remains the application foundation. The work must preserve Libre's existing navigation model, visual language, data model, workflows, permissions, audit trail, and deployment approach wherever practical.

Do not replace Libre with a separately designed application. Do not remove or duplicate existing Libre functions.

## 2. Verified Libre interface conventions

The upstream Libre CMMS source currently uses:

- A single-page browser application in `public/js/app.js`, with hash-based navigation and no frontend build step or external UI framework.
- A persistent dark teal left sidebar, grouped navigation links, and an active-link treatment.
- A white top bar containing global search and utility controls.
- A light gray page background, white bordered cards, compact KPI tiles, tables, filters, status pills, and modal dialogs.
- CSS custom properties in `public/css/app.css` for brand, background, panel, text, border, status, radius, and shadow tokens.
- Entity-driven list/detail/edit screens whose metadata comes from `GET /api/meta`.
- Responsive behavior that converts the sidebar into a mobile drawer and stacks multi-column layouts on narrow screens.

MediCore additions must use these same conventions rather than introducing a second design system.

## 3. Branding and visual rules

1. Keep Libre's existing layout geometry and component patterns.
2. Apply MediCore identity through the existing logo/organization branding and a restrained set of CSS variables; retain strong contrast and readable status colors.
3. Keep the sidebar dark teal, the content canvas light, and information panels white with subtle borders.
4. Use existing button, card, KPI, table, pill, modal, form, toast, and responsive patterns.
5. Avoid large decorative graphics, oversized dashboards, gradients throughout the application, and unrelated navigation patterns.
6. Arabic/English support must be implemented as a consistent localization layer. Arabic must support RTL direction without breaking table controls, numeric values, QR scanning, or existing data.
7. Mobile layouts must prioritize scanning, quick status entry, and readable asset information.

## 4. Navigation integration

Add a clearly grouped **MediCore MEME** section to the existing sidebar. Do not replace Libre's current groups.

Proposed navigation:

- MEME Overview
- Daily Biomedical Rounds
- Round History
- Biomedical Alerts
- AI Recommendations
- MEME Reports

Existing Libre groups and screens remain available, including Equipment, Maintenance, Inventory, Procedures/Testing, Parts, Organization, Reports, and Administration (subject to the signed-in role's permissions).

The active navigation item must use the same `.active` sidebar treatment as Libre.

## 5. Screen specifications

### 5.1 MEME Overview

Purpose: show biomedical engineering operational priorities, not duplicate the full Libre dashboard.

Use Libre KPI tiles and card/table patterns.

Suggested KPI tiles:
- Total medical assets
- Operational assets
- Out-of-service assets
- PM overdue
- Today's rounds completed
- Open biomedical alerts

Below the KPIs:
- **Needs attention:** compact table of high-priority assets, status, department, and linked work order.
- **Today's rounds:** progress summary by department/team.
- **Maintenance pressure:** overdue PM and open corrective work orders.
- **Recent activity:** latest rounds and reviewed AI recommendations.

Every KPI must navigate to a filtered existing Libre list or a MEME screen. Do not create a metric with no traceable source.

### 5.2 Daily Biomedical Rounds

Purpose: record an engineering inspection round. This is not the same as Libre Inventory Mode; inventory verifies presence/location, while a biomedical round records an equipment condition check.

Screen structure:
1. Page heading and actions: Start Round, Resume Round, Round History.
2. Round context: facility, department, assigned engineer/team, date, and optional shift.
3. Scan/input area: accept the existing Libre asset QR/barcode lookup conventions; also allow manual asset-tag search.
4. Asset result card: asset tag, model, serial number, department/room, criticality, current status, and open work orders.
5. Inspection outcome: Operational, Needs Attention, or Out of Service.
6. Notes and optional evidence attachment.
7. Save item and continue; complete round only after a confirmation step.

A round must not silently change the canonical asset status. If an outcome indicates a required status change, create a reviewable action or work-order handoff using an explicitly authorized workflow.

### 5.3 Round History

Use Libre's standard filter toolbar and table style.

Columns:
- Round number
- Date/time
- Facility / department
- Engineer/team
- Assets checked
- Findings count
- Round status

Selecting a row opens a detail view with the ordered asset observations and audit information.

### 5.4 Biomedical Alerts

Use existing status pills and severity treatments.

Alert types may include:
- Out-of-service equipment
- Critical asset with unresolved corrective work
- PM overdue
- Repeated finding during rounds
- Calibration due for test equipment
- Recall or safety notice already recorded in Libre

Each alert must show its source record and a direct link to the relevant Libre asset, work order, PM schedule, recall, or test record. Avoid duplicate alert records when an existing Libre notification or flag is sufficient.

### 5.5 AI Recommendations

AI is an advisory panel, not an autonomous operator.

Each recommendation must display:
- Related asset and department
- Recommendation category and priority
- Evidence used (linked Libre records)
- Explanation and limitations
- Generated timestamp and model/ruleset version
- Review status: Pending, Accepted, Rejected, or Needs More Information
- Reviewer and review timestamp after human review

AI must never automatically close work orders, change an asset to In Service, alter inventory, approve purchases, override a test result, or declare equipment safe for patient use.

### 5.6 MEME Reports

Use the existing Libre report conventions and export behavior where possible.

Initial reports:
- Biomedical rounds completion by department
- Equipment findings by category and department
- Repeated faults by asset/model
- Out-of-service duration and return-to-service history
- PM compliance alongside round findings
- Engineer/team activity, with role-appropriate access

Every report must state its date range and filters.

## 6. Reuse-first component and workflow map

| MEME need | Libre capability to reuse |
|---|---|
| Asset identity and details | `assets`, `models`, asset detail screens |
| Department/facility selection | `facilities`, `departments` |
| Corrective action handoff | `work_orders` and existing work-order workflow |
| PM visibility | `pm_schedules`, PM planner, PM reports |
| QR/barcode lookup | Existing asset label and lookup behavior |
| Recall/safety flags | Existing `recalls`, asset flags, notifications |
| Attachments/evidence | Existing attachment/file mechanisms |
| User and team assignment | Existing users, teams, roles |
| Traceability | Existing audit log and workflow signatures |
| Dashboard presentation | Existing KPI/card/table styles |

Do not create a second asset register, second work-order engine, or second inventory system.

## 7. Technical integration constraints

- Keep the existing Node.js server, SQLite database, and vanilla JavaScript frontend.
- Keep the existing `api()` client wrapper and its same-origin session behavior.
- Every non-GET API request must continue to use the existing `X-Libre: 1` CSRF header.
- Reuse the current metadata-driven entity screens for entities that fit the generic CRUD model.
- Add custom screens only for workflows that need dedicated interaction, such as a round scan/inspection sequence.
- Server-side authorization is mandatory; hiding a menu item is not access control.
- Preserve existing records and backward compatibility. Database changes must be additive, idempotent migrations.
- New writes and consequential workflow transitions must be auditable.
- Do not add a cloud dependency or require internet access for core local operation.
- Keep all existing Libre tests passing and add focused tests for every new workflow.

## 8. Proposed implementation order

1. Baseline review: inspect the current fork, default branch, existing tests, schema, auth, routing, and QR lookup before coding.
2. UI shell integration: add MEME navigation and a placeholder Overview using existing Libre styles.
3. Daily Rounds vertical slice: persistence, role checks, audit, scan lookup, record findings, complete/cancel, and tests.
4. Round History and links to existing assets/work orders.
5. Biomedical Alerts using existing flags/notifications where possible.
6. MEME reports and Arabic/English RTL support.
7. AI recommendations only after evidence access, data minimization, audit, and human-review rules are implemented.

## 9. Acceptance criteria

- Existing Libre screens and workflows remain usable.
- MEME screens visually belong to Libre and use its existing component conventions.
- A technician can complete a round on a mobile browser using QR or manual asset lookup.
- Round observations are linked to real Libre assets and traceable to the acting user.
- A round finding does not silently alter equipment status or close a work order.
- AI output is explainable, versioned, reviewable, and non-autonomous.
- All new screens respect role permissions and work with the local on-premise deployment.
- No existing data is lost during upgrade.

## 10. Source files reviewed

Upstream repository: `BetterBiomed/libre-cmms`

- `README.md`
- `package.json`
- `server/schema.js`
- `server/db.js`
- `server/server.js`
- `public/js/app.js`
- `public/css/app.css`
- `docs/API.md`

This document describes a proposed design. It does not claim that MEME runtime features have already been implemented.
