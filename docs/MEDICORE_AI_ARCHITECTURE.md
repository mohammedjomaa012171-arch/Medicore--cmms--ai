# MediCore AI Architecture — Biomedical Maintenance Assistant

## 1. Purpose and safety boundary

The AI capability is an assistant for biomedical equipment management. It may help biomedical engineers and technicians identify maintenance risk, plan preventive work, forecast spare-parts demand, and understand maintenance history or downtime. It must not replace qualified staff, operate equipment, create/close work orders autonomously, change stock, or make clinical decisions.

**Prohibited:** clinical diagnosis, treatment, triage, patient-specific risk assessment, patient-data processing, and advice to alter device settings during patient care. The CMMS must not collect or transmit patient data to the AI engine.

The current application has only a deterministic PM-due rule in `/api/recommendations`. It is not a machine-learning model and does not implement failure prediction, optimization, or forecasting. This document proposes a modular path to those capabilities without changing the existing behavior or requiring a paid external service.

## 2. Logical modules

```text
Biomedical engineer / technician
        │ asks, reviews, accepts/rejects
        ▼
Existing browser ─────► Existing authenticated CMMS API
                                  │ role checks + audit
                                  ▼
                         AI Recommendation Facade
                           ├── input/PHI policy gate
                           ├── equipment failure-risk module
                           ├── PM recommendation module
                           ├── maintenance scheduling module
                           ├── spare-parts demand module
                           ├── maintenance-history analysis
                           ├── equipment downtime analysis
                           ├── explanation/confidence normalizer
                           └── persistence + human-review workflow
                                  │
                           Engine adapter boundary
                           ├── rules (initial/default)
                           └── optional approved local model (later)
```

Keep the recommendation facade, capability modules, and engine adapter as separate interfaces. Start with deterministic rules and statistical methods that can run locally. A model adapter is optional, feature-flagged off by default, and must not be required for the CMMS to run. No external paid AI service or network integration is part of this milestone.

### Capability contracts

| Module | Inputs (maintenance domain only) | Output (advisory only) |
| --- | --- | --- |
| Failure-risk prediction | Equipment category/model, age if available, risk class, completed work-order history, failures and operating-maintenance history where collected | Risk band for a defined horizon, evidence/reason codes, data sufficiency, validated confidence metadata |
| Preventive-maintenance recommendations | PM interval, last completed PM date, open work, approved checklist identifiers, maintenance history | Candidate PM task/window, rationale, due-date evidence, urgency band; never an equipment control action |
| Maintenance scheduling optimization | Candidate maintenance tasks, technician skills/availability, approved service windows, task duration, parts availability | Ranked proposed schedule alternatives with constraints and trade-offs; no calendar/work-order writes without staff approval |
| Spare-parts demand forecasting | Historical work-order part issues, current on-hand/minimum quantities, lead-time and supplier data if explicitly added | Time-bounded demand range and reorder suggestion with assumptions; never a stock adjustment or purchase order |
| Maintenance-history analysis | Work-order descriptions/status/dates, failure codes, parts used, PM events | Search/summarization and recurring-pattern suggestions with source work-order references; distinguish correlation from cause |
| Downtime analysis | Work-order downtime, equipment identifiers/categories, dates, reason codes | Trends, outlier candidates, and contributing documented factors with time window and source records; no patient-impact inference |

## 3. Recommendation envelope

Every item must be reviewable and traceable. The API should return a versioned, typed envelope rather than unstructured model prose:

```json
{
  "id": 812,
  "category": "preventive_maintenance",
  "asset_id": 123,
  "summary": "Review the approved PM checklist this week.",
  "reasons": [
    {"code": "PM_INTERVAL_ELAPSED", "text": "The recorded PM interval elapsed on 2026-12-10."}
  ],
  "evidence": [
    {"source_type": "asset", "source_id": "123", "field": "last_maintenance_date", "revision": "row-version"}
  ],
  "confidence": {"level": "high", "score": null, "calibration_version": null},
  "uncertainty": ["No recent operating-hour data is recorded."],
  "generated_at": "2026-12-17T23:00:00+00:00",
  "expires_at": "2026-12-24T23:00:00+00:00",
  "engine": {"name": "pm_due_rules", "version": "1"},
  "advisory_only": true,
  "review": {"status": "pending"}
}
```

Confidence levels must describe evidence sufficiency and validated performance, not imply certainty. A numeric score is nullable and may be exposed only when calibrated for that capability and evaluation population. Preserve reason codes, source record IDs/revisions, engine/model version, input snapshot fingerprint, timestamps, and reviewer decisions. Do not store model chain-of-thought; store concise reasons and evidence references instead.

## 4. Additive database design

Do not modify or rename existing `users`, `assets`, `work_orders`, `parts`, `work_order_parts`, or `audit_log` columns in the first AI milestone. Add versioned migrations and additive tables; keep all new AI capabilities optional and leave existing `/api/recommendations` response shape unchanged.

Proposed entities:

```text
recommendation_runs
  id PK
  requested_by FK users.username
  capability                 -- one of the modules above
  engine_name, engine_version
  status                     -- queued/running/completed/failed
  input_fingerprint          -- hash of minimized source identifiers/versions
  created_at, completed_at
  error_code                 -- sanitized; no prompt/input dump

recommendations
  id PK
  run_id FK recommendation_runs.id
  asset_id FK assets.id
  category, summary, priority
  reasons_json               -- stable reason codes + short explanations
  uncertainty_json
  confidence_level           -- insufficient/low/medium/high
  confidence_score nullable  -- constrained to [0,1], only if calibrated
  calibration_version nullable
  engine_name, engine_version
  status                     -- pending/accepted/rejected/expired/superseded
  created_at, expires_at

recommendation_evidence
  id PK
  recommendation_id FK recommendations.id
  source_type, source_id, source_revision
  source_field, evidence_hash
  captured_at

recommendation_reviews
  id PK
  recommendation_id FK recommendations.id
  reviewer FK users.username
  decision                   -- accepted/rejected/modified
  review_note                -- bounded, non-clinical; do not enter patient data
  reviewed_at

```

Add indexes for `(status, created_at)`, `(asset_id, created_at)`, `(run_id)`, and `(recommendation_id, reviewed_at)`. Enforce foreign keys, allowed capability/status values, and confidence bounds in the database. Keep review events append-oriented; do not overwrite earlier decisions. If linking an accepted recommendation to a work order is needed, add a nullable `source_recommendation_id` to `work_orders` in a later migration and backfill nothing. Existing work orders remain valid.

Use migration versions with explicit rollback/forward-only policy, a schema-version table, and migration tests against a copy of the pre-AI schema. Persist only minimized inputs and evidence references/hashes, not full source documents or arbitrary user notes.

## 5. Versioned API proposal

Keep all existing routes and authentication behavior backward-compatible. Add a separate, role-protected versioned namespace, for example `/api/v1/ai`:

| Method / route | Purpose and controls |
| --- | --- |
| `POST /api/v1/ai/recommendation-runs` | Request one or more enabled capabilities for authorized asset IDs and a bounded time horizon. Require CSRF; create an auditable run; validate fields and reject patient/clinical payloads. |
| `GET /api/v1/ai/recommendation-runs/{id}` | Return run status and sanitized failure code to its authorized requester/role. |
| `GET /api/v1/ai/recommendations?asset_id=&category=&status=&cursor=` | Paginated list of advisory envelopes. Apply route-level `recommendations:read`; default to pending, non-expired items. |
| `GET /api/v1/ai/recommendations/{id}` | Return one recommendation with evidence references and review history authorized for the current role. |
| `POST /api/v1/ai/recommendations/{id}/reviews` | Require `recommendations:review`, CSRF, and an explicit accept/reject/modified decision. Persist reviewer and timestamp. This records a decision only; it does not change inventory or execute work. |
| `POST /api/v1/ai/recommendations/{id}/work-orders` | Optional later step: require an accepted recommendation and fresh human confirmation, then call existing work-order domain logic and record the source link. Never run as a background AI action. |

Requests are idempotent where possible and bounded by pagination, asset count, and time horizon. Return `403` for missing scope and explicit `422` validation errors; surface engine failures instead of returning empty success-shaped advice. Add audit events for run requests, reads if policy requires them, and all review decisions.

## 6. Human review and authorization

- The existing route-level role matrix remains authoritative; add distinct `recommendations:read` and `recommendations:review` permissions rather than relying on UI visibility.
- Biomedical engineers own recommendations and may review/accept them. Technicians may receive only the review capabilities explicitly approved by hospital policy. Department heads receive aggregate reports only unless separately authorized.
- Acceptance records a human decision; it does not automatically create a work order. A separate, explicit user action can use the existing work-order API.
- Every recommendation is visibly labeled “advisory only,” with the reviewer, evidence and age of evidence available before action.
- Failed or insufficient-data evaluations must clearly say “no recommendation” and explain why.

## 7. Data, privacy, and model governance

- Allowlist equipment/maintenance fields at the context builder. Do not accept patient identifiers, patient observations, clinical notes, treatment data, or prompts containing them.
- Do not train on hospital data by default. Any future model/data use requires hospital privacy/security review, vendor and retention review, legal/regulatory approval, and documented governance.
- Treat work-order free text and imported files as untrusted content, not system instructions. Limit retrieval to approved manufacturer manuals/checklists and preserve document revision/citation.
- Use a private, approved, optional inference adapter only after threat modeling. No model gets SQL write access, shell/network tools, device controls, or work-order/inventory mutation tools.
- Log source IDs, hashes, rules/model version, and review outcomes; avoid logging raw prompts or sensitive text.

## 8. Evaluation and rollout gates

1. Define measurable capability-specific acceptance criteria with biomedical engineering and safety owners.
2. Establish de-identified historical datasets and temporal test splits. Evaluate calibration, false-positive/negative risk, forecast error, schedule constraint violations, evidence quality, and reviewer override rates.
3. Keep deterministic rules as a baseline; run new modules in offline/shadow mode before staff-facing display.
4. Require source-grounded explanations, confidence calibration, bias/error analysis across equipment classes, monitoring, rollback and incident procedures.
5. Launch behind a feature flag defaulting off for model-backed capabilities. Obtain formal approval before any live model, data export, or workflow integration.

No model-backed recommendation engine is implemented or enabled by this architecture document.
