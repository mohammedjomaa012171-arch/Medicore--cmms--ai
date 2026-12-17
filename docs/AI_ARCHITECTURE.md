# AI Assistance Architecture and Safety Boundary

## Purpose and current implementation

AI assistance in MediCore is restricted to **biomedical maintenance recommendations**. It must not make or imply patient-specific, diagnostic, treatment, triage, or other clinical decisions. It must never control equipment, close work orders, issue parts, or perform maintenance autonomously.

The current MVP does not call an AI/LLM service. Its `/api/recommendations` endpoint applies a transparent deterministic rule:

1. Select active equipment.
2. Derive a PM due date from `last_maintenance_date + pm_interval_days`; if there is no recorded maintenance date, mark the PM due today.
3. Return only due/overdue equipment with a standard recommendation to review the approved checklist and schedule a qualified technician.
4. Mark each result `advisory_only: true` and state that the scope is not a clinical decision.

This rule is intentionally explainable and locally executable. It does not currently use the recorded risk level, analyze service notes, predict failures, or learn from outcomes. Those are not implied capabilities.

## Logical architecture

```text
Biomedical engineer / technician
             │ reviews and decides
             ▼
Browser UI ──same-origin──► authenticated CMMS API
                                  │
                                  ├── role and CSRF checks
                                  ├── deterministic PM advisory service (current)
                                  ├── asset/work-order/parts data in SQLite
                                  └── audit events

Future, gated extension only:
approved maintenance records/manuals ─► private advisory adapter ─► draft recommendation
                                           │                         │
                                      no write tools          human review required
```

The browser is an untrusted client. Authorization belongs in the API, not in UI visibility rules. Any future model adapter must sit behind the same authorization boundary and return a draft for a qualified staff member to accept, edit, or reject.

## Permitted inputs

For the present rule, use only biomedical asset and maintenance-schedule fields: asset identifier/tag, active status, last PM date, and PM interval. A future maintenance-only assistant may use the minimum necessary equipment metadata, work-order history, approved maintenance checklists, and manufacturer service documentation after source licensing, security, and hospital engineering approval.

Do not send patient identifiers, patient records, clinical observations, treatment information, or other protected health information to this feature. The application is not a clinical record and provides no patient-care workflow.

## Mandatory behavior and guardrails

- **Maintenance-only scope:** Advice may identify due PM, summarize documented maintenance history, or suggest reviewing an approved checklist. It cannot assess clinical risk to a patient or recommend clinical action.
- **Human decision:** A biomedical engineer or authorized technician must review and own the next step. AI output is never written directly as a work-order status, stock movement, equipment setting, or clinical instruction.
- **No autonomous tools:** Do not give a model database write access, shell/network access, device-control interfaces, or tools that create/close work orders or adjust inventory.
- **Evidence and uncertainty:** Future generated recommendations must cite the specific approved manual/checklist revision or maintenance records used. State when evidence is missing or conflicting; do not invent a procedure, interval, part, or safety claim.
- **Untrusted source handling:** Treat user-entered work-order notes and imported documents as untrusted data, not instructions. Restrict sources to approved repositories and defend retrieval/prompt construction against embedded instructions.
- **Least privilege and privacy:** Apply the user's existing role checks before retrieval. Minimize model inputs, redact unnecessary identifiers, prevent cross-department data leakage, and do not retain prompts/outputs beyond approved audit and retention policy.
- **Visible provenance:** Label output as a maintenance advisory, show evidence and generation/rule version, and distinguish generated text from approved manufacturer instructions.
- **Safe failure:** On provider, retrieval, validation, or timeout errors, show an explicit unavailable/error state. Do not silently substitute guessed advice or return success-shaped empty recommendations.
- **Auditability:** Record who requested and reviewed an advisory, the source record/document identifiers and revisions, the model/rule version, and accept/edit/reject outcome without copying patient data into logs.

## Future model integration (not enabled)

If a model is later approved, use a private, hospital-governed inference boundary with a narrow typed request and response. The adapter should have no write-capable tools. Validate output against a schema such as:

```json
{
  "scope": "maintenance",
  "advisory_only": true,
  "asset_id": 123,
  "recommendation": "Review the approved preventive-maintenance checklist.",
  "evidence": [
    {"source_id": "manual-456", "revision": "approved-revision"}
  ],
  "uncertainty": "The last service record is incomplete.",
  "model_or_rule_version": "maintenance-advisor-v1"
}
```

Do not treat a model confidence score as calibrated probability unless it has been validated for that specific task. No public model endpoint, training use of hospital data, autonomous action, or external data transfer should be enabled without formal privacy/security approval, vendor review, threat modeling, and hospital governance sign-off.

## Evaluation and release gates

Keep the deterministic rule as the baseline. Before any model pilot:

1. Have clinical-safety and biomedical-engineering owners approve the narrowly defined use case and excluded use cases.
2. Build a de-identified, representative maintenance evaluation set with source-grounded expected outputs and reviewer labels.
3. Run offline evaluation and a read-only shadow phase; compare recommendations to the deterministic baseline and qualified staff decisions.
4. Measure incorrect/unsupported recommendations, missed due maintenance, evidence citation quality, subgroup/device-category differences, and reviewer override rates.
5. Require documented human review, rollback criteria, versioned prompts/models, access control, monitoring, and an incident response path before enabling any user-facing generated output.

This document describes a future-safe boundary, not a claim that the MVP contains a generative AI feature or is approved for clinical use.
