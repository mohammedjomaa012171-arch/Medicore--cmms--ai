# MediCore CMMS AI — Proposed Architecture

**Status:** phased architecture proposal. The current application remains a rule-based CMMS MVP; predictive AI is not yet implemented.

## 1. Mission and safety boundary

MediCore CMMS AI supports hospital biomedical engineering teams in maintaining equipment, planning work, understanding maintenance history, and managing spare parts. It is not a clinical system: it must not diagnose patients, recommend treatment, interpret patient data, or make autonomous decisions about clinical service availability. Do not store patient-identifiable or clinical information in this platform.

AI output is advisory. A qualified biomedical engineer or authorized hospital staff member remains accountable for review, prioritization, and action.

## 2. Proposed modular architecture

Preserve the current browser UI, Python application, domain rules, and persistence. Add an internal application-service boundary so AI modules can be introduced incrementally without coupling model code to HTTP handlers or the interface.

```text
Bilingual Web UI
      |
Existing authenticated JSON API
      |
CMMS Domain Services
  |       |         |
Assets  Work      Inventory / Reports
        Orders
      |
Recommendation Service (feature-flagged)
  |          |             |
Rules      Analytics    Model adapters
  |          |             |
  +------ Evidence & explanation builder
                 |
       Recommendation records
                 |
       Engineer review / feedback
                 |
       Audit trail and evaluation data
```

Logical modules:

- asset_profile: equipment identity, category, manufacturer/model, department, location, criticality/risk, active status, and service age where known.
- maintenance_history: work orders, dates, maintenance/failure descriptions, fault codes, downtime, parts consumed, and verified outcomes.
- risk_engine: transparent baseline rules first; optional statistical/ML predictors only after data-quality and validation gates.
- pm_planner: preventive maintenance due-date rules and configurable policies.
- schedule_optimizer: proposed work sequencing based on priority, due date, skills, workload, access windows, and parts availability.
- spare_parts_forecaster: usage trends, reorder thresholds, lead times, criticality, and uncertainty.
- history_analyzer: recurring faults, repeat repairs, MTBF where data supports it, and repair patterns.
- downtime_analyzer: downtime totals, trends, recurrence, and equipment/department comparisons.
- explanation_service: evidence, reasons, data freshness, confidence/uncertainty, and limitations for every recommendation.
- feedback_and_audit: engineer review, accept/reject/defer decisions, reason codes, and tamper-evident audit strategy.

## 3. Capabilities and phased maturity

| Capability | Initial implementation | Later validated capability |
| --- | --- | --- |
| Equipment failure-risk prediction | Transparent rule-based risk indicators | Calibrated model using verified historical failures and exposure time |
| Preventive maintenance recommendations | Existing due-date rules plus configurable policies | Evidence-based interval suggestions evaluated against outcomes |
| Maintenance scheduling optimization | Deterministic priority and due-date sorting | Constraint-based optimization with staff, skills, workload, and parts |
| Spare-parts demand forecasting | Minimum-stock and consumption summaries | Forecasts with lead-time and uncertainty estimates |
| Maintenance-history analysis | Repeat-fault and repair-history summaries | Text analysis only after standardized, reviewed data |
| Equipment downtime analysis | Existing downtime totals and per-asset summaries | Trend, recurrence, and operational impact analysis |

Do not label simple rules as machine learning. Show the method used: rule_based, statistical, or ml_model.

## 4. Recommendation lifecycle

1. Collect only authorized CMMS maintenance and inventory data.
2. Validate required fields, timestamps, units, asset identity, and data freshness.
3. Generate a candidate recommendation using a versioned rule or model.
4. Attach evidence, reasons, assumptions, confidence/uncertainty, and method version.
5. Persist the recommendation before displaying it.
6. Present it to the authorized biomedical engineering role.
7. Record the human decision and optional rationale.
8. Track resulting work orders and outcomes for later evaluation.
9. Monitor performance and suspend a model when drift, poor calibration, or unsafe behaviour is detected.

No recommendation should automatically close an asset, cancel a work order, order parts, or override an engineer's decision.

## 5. Explainability and confidence

Every recommendation should expose its type and affected asset, suggested action and urgency, method/version, confidence or uncertainty with a documented definition, supporting evidence, data window and freshness, missing data and limitations, and human review state.

A confidence value is not a probability of safety or failure unless statistically calibrated and validated for that precise interpretation. When evidence is insufficient, return insufficient_data rather than a misleading score.

## 6. Proposed additive data model

Do not repurpose existing tables in-place. Introduce explicit migrations and additive tables only when implementing each feature.

### maintenance_events

- id, asset_id (FK), work_order_id (nullable FK), event_type
- occurred_at, fault_code (nullable), failure_mode (nullable)
- downtime_minutes, resolution_code (nullable), verified_by (nullable user FK), created_at

Use controlled vocabularies for event/failure/resolution codes. Avoid uncontrolled free text that could capture sensitive information.

### recommendations

- id, asset_id (FK), recommendation_type, suggested_action, priority
- status: proposed/reviewed/accepted/rejected/deferred/expired
- method_type, method_version, confidence_value (nullable), confidence_label
- evidence_json, limitations_json, data_window_start, data_window_end
- generated_at, expires_at (nullable), created_by (system/service identity)

### recommendation_reviews

- id, recommendation_id (FK), reviewer_username (FK), decision
- reason_code (nullable), bounded maintenance-only comment, reviewed_at
- linked_work_order_id (nullable FK)

### model_registry (only when models are introduced)

- id, model_key, version, method_type, artifact_digest
- training_data_window, evaluation_summary_json, approved_by, approved_at
- active, created_at

### forecast_runs

- id, forecast_type, scope_key, method_version
- input_window_start, input_window_end, result_json
- generated_at, expires_at

Validate JSON structure and size, index foreign keys/common filters, define retention, and provide migration rollback plans. Keep the existing SQLite schema operational; evaluate PostgreSQL separately for multi-user production.

## 7. Proposed API surface

Keep all existing routes and response contracts unchanged. Add endpoints only with implemented features and permission tests:

- GET /api/ai/recommendations — list recommendations, filterable by asset, type, priority, and status.
- GET /api/ai/recommendations/{id} — detail with evidence and limitations.
- POST /api/ai/recommendations/{id}/review — accept/reject/defer with CSRF and reviewer authorization.
- GET /api/ai/assets/{asset_id}/risk — advisory risk factors and data sufficiency, not a safety certification.
- GET /api/ai/forecasts/spare-parts — inventory forecast and uncertainty.
- GET /api/ai/analytics/downtime — downtime trends and recurrence summaries.

Use explicit permissions such as recommendations:read, recommendations:review, and forecasts:read. Do not grant them implicitly to every role. Document and test administrator configuration and biomedical-engineer review privileges.

## 8. Model validation and governance

Before enabling an ML model, establish a representative maintenance dataset with verified labels and provenance; use time-aware and site/equipment-aware evaluation to reduce leakage; compare with simple baselines; report precision/recall, calibration, false-alert burden, and performance by equipment category; document missingness, class imbalance, drift, and limitations; require biomedical engineering approval; version data, features, code, model, and evaluation; provide rollback/disable controls; and monitor post-deployment performance.

Never claim predictive accuracy until independent evaluation supports it.

## 9. Low-cost implementation strategy

Start with Python standard-library services and transparent SQL/rule-based analytics to preserve the no-third-party-dependency MVP. Keep the model adapter optional so a locally hosted open-source model or statistical package can be evaluated later without a paid API or external cloud service. Pin, scan, document, and justify every added dependency.

## 10. Delivery sequence

1. Improve maintenance data quality and controlled fault taxonomies.
2. Add migrations and recommendation persistence behind a feature flag.
3. Implement explainable rule-based recommendations and engineer review.
4. Add downtime/history analytics and spare-parts summaries.
5. Validate scheduling heuristics with real biomedical engineering workflows.
6. Collect verified outcomes and evaluate predictive models offline.
7. Introduce only validated models in shadow mode before advisory release.

**Non-negotiable boundary:** MediCore CMMS AI assists biomedical engineers; it does not replace professional judgment, make clinical decisions, or operate autonomously.
