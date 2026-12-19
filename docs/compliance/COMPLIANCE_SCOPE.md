# MediCore MEME — Compliance Scope

**Status:** Initial documented baseline; not a certification or legal opinion.

## Intended purpose
MediCore MEME is a biomedical equipment computerised maintenance management system (CMMS) supporting authorised hospital biomedical engineering teams with equipment registration, preventive/corrective work orders, maintenance history, spare-parts inventory, downtime reports, user roles, audit events and maintenance-only advisory functions.

It supports, but does not replace, qualified biomedical engineering judgement.

## Explicit exclusions
Unless separately assessed and approved, the product must not diagnose, screen, monitor or treat patients; recommend clinical treatment; issue clinical alarms; control or configure medical devices; act as an EMR/HIS; or collect patient-identifiable or clinical data. It must not autonomously approve/close consequential work orders, issue or adjust stock, change permissions, or modify its own security policy.

Any change to intended purpose or these boundaries requires a documented regulatory, safety, privacy and security impact assessment before implementation or release.

## Jurisdictions
- **Initial market: Sudan.** Verify current laws, Ministry of Health requirements, Standards and Metrology requirements, procurement obligations, records rules, cybersecurity and data-location requirements against authoritative sources and qualified local advice.
- **Conditional EU/EEA.** Assess GDPR, national implementing laws, cybersecurity obligations and medical-device rules when marketed/deployed there or processing personal data within territorial scope. A developer's physical location alone does not determine applicability.
- **Other markets.** Perform a separate jurisdiction assessment before deployment.

## Classification assumptions
The current product is treated as maintenance-management software, not automatically medical-device software. This is a working assumption, not a binding classification. Reassess if the intended purpose includes device control, clinical decisions, clinical alarms or other regulated functions.

ISO 13485, ISO 14971, IEC 62304, IEC 82304-1 and IEC 62366-1 are conditional assessment items, not blanket requirements or certifications for this CMMS.

## Data boundary
Primary data includes equipment identifiers and technical details, department/location, maintenance work orders, parts, staff accounts, audit records and operational reports. Patient data is out of scope. Avoid patient names, medical record numbers, diagnoses, images and clinical notes.

## Compliance states
Use only: Not assessed; Applicable; In progress; Implemented — evidence pending; Verified; Not applicable — justified; External review required. Never claim product-wide certification, approval or compliance without objective evidence and authorised review.

## Change control
Review this scope whenever functionality, data types, AI capabilities, integrations, hosting, target jurisdiction or intended users change. Record reviewer, date, decision and affected requirements.
