# MediCore MEME — Compliance Register

**Status:** Baseline register; applicability and evidence are not fully verified.  
**Owner:** Product owner to assign a named compliance lead before pilot.

This register identifies assessment areas, not a claim that the product meets them. Confirm current editions and obtain authoritative standards before detailed implementation.

| ID | Source / area | Applicability | Expected control / evidence | Initial status |
|---|---|---|---|---|
| LEG-SD-01 | Sudanese laws and regulations | External review required | Current official instruments and written local counsel advice on software, data, cybersecurity, records, procurement, hosting and transfers | External review required |
| REG-SD-02 | Sudan Ministry of Health requirements | External review required | Written authority/customer confirmation of hospital IT, biomedical maintenance records and reporting requirements | External review required |
| STD-SD-03 | Sudanese Standards and Metrology | External review required | Official catalogue and applicable editions for software, IT equipment, labels, printers and procurement | External review required |
| QMS-01 | ISO 9001 | Assess | Quality processes, document control, corrective actions and internal review evidence | Not assessed |
| SW-LC-01 | ISO/IEC/IEEE 12207 | Assess | Lifecycle plan, requirements traceability, design/change/release records | Not assessed |
| SW-Q-01 | ISO/IEC 25010 | Assess | Quality requirements and verification for suitability, reliability, security, usability and maintainability | Not assessed |
| SW-T-01 | ISO/IEC/IEEE 29119 | Assess | Test plans, cases, results, defect records and risk-based test coverage | Not assessed |
| SEC-01 | ISO/IEC 27001 and 27002 | Assess | Risk assessment, security control mapping, policies and evidence | Not assessed |
| PRIV-01 | ISO/IEC 27701 | Conditional | Privacy management assessment where personal-data processing warrants it | Not assessed |
| BCM-01 | ISO 22301 | Assess | Business impact analysis, recovery objectives and restore exercises | Not assessed |
| APP-SEC-01 | OWASP ASVS / OWASP Top 10 | Recommended baseline | Versioned control mapping, application tests and remediation evidence | In progress |
| HEALTH-SEC-01 | IEC 81001-5-1 | Assess | Applicability rationale and health-software cybersecurity lifecycle evidence | Not assessed |
| HEALTH-NET-01 | IEC 80001-1 | Conditional | Hospital network risk assessment where IT networks incorporate connected medical devices | External review required |
| MDSW-01 | ISO 13485 | Conditional | Intended-purpose and regulatory classification review; not a blanket CMMS certification | Not assessed |
| MDSW-02 | ISO 14971 | Conditional | Medical-device risk management applicability decision | Not assessed |
| MDSW-03 | IEC 62304 | Conditional | Medical-device software lifecycle applicability decision | Not assessed |
| MDSW-04 | IEC 82304-1 | Conditional | Health software product safety applicability decision | Not assessed |
| MDSW-05 | IEC 62366-1 | Conditional | Medical-device usability engineering applicability decision | Not assessed |
| CAL-01 | ISO/IEC 17025 | Conditional | Verify competence/accreditation of calibration/testing laboratories; not a CMMS certification | External review required |
| INT-01 | HL7 v2 / FHIR | Conditional | Interface specification, conformance and security tests if implemented | Not assessed |
| INT-02 | DICOM | Conditional | DICOM conformance and integration tests if implemented | Not assessed |
| A11Y-01 | WCAG 2.2 AA | Product target | Accessibility evaluation for keyboard, labels, contrast, errors and bilingual RTL UI | In progress |
| DATA-01 | Data minimisation and retention | Applicable | Data inventory, patient-data exclusion, retention and access review | In progress |
| SEC-02 | Access control and department isolation | Applicable | Role matrix, per-route authorization, IDOR tests and review of PR #9/#10 | In progress |
| OPS-01 | Backup, restore and recovery | Applicable | Backup policy and successful clean-environment restore evidence | Not assessed |
| WIN-01 | Windows deployment | Applicable | Clean-machine install/update/uninstall and least-privilege test records | Not assessed |
| AI-01 | AI governance | Applicable when AI advisory functions are enabled | Human oversight, provenance, evaluation, monitoring and no autonomous consequential actions | In progress |

For each row, maintain exact source title/edition/date, jurisdiction, applicability rationale, control owner, linked requirements/tests, evidence location, verification date, reviewer, status and next review date. Do not copy copyrighted standards text into this repository; obtain authorised editions for clause-level mapping.
