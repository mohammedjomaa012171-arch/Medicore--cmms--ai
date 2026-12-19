# MediCore MEME — Verification Matrix

**Status:** Planned verification baseline. “Implemented” is not “verified”; attach dated evidence before changing status.

| Gate | Risk / requirement | Verification method | Evidence to retain | Status |
|---|---|---|---|---|
| V-01 | Server-side role permissions on every API route | Enumerate routes and test each role for allowed/denied operations | Route-permission matrix and automated report | In progress; review PR #9/#10 |
| V-02 | Hospital/department isolation and IDOR | Cross-department reads/writes, nested IDs, reports, QR, exports and parts references | Negative API tests and security review | In progress; PR #9/#10 review required |
| V-03 | Authentication/session lifecycle | Login throttling, CSRF, expiry, logout revocation, role change and cookie flags | Automated tests and config evidence | Partial; gaps in technical audit |
| V-04 | TLS, headers and secrets | Inspect deployment, TLS, headers and secret storage/rotation | Deployment checklist and scan results | Not verified |
| V-05 | Audit integrity | Attempt unauthorised alteration/deletion; verify actor/time/action coverage | Audit tests and log-control review | Not verified |
| V-06 | Backup and restore | Restore to clean isolated environment; verify record integrity | Dated restore report and recovery timings | Not verified |
| V-07 | Migrations and rollback | Apply migrations to representative copy; test rollback/recovery | Migration logs and before/after validation | Not verified |
| V-08 | Windows install/update/uninstall | Clean supported Windows machine, least privilege, upgrade and rollback | OS/build details, logs and sign-off | Not verified |
| V-09 | QR and print station | Verify requester, department, quantity, approval, print/reprint trace and asset resolution | Workflow test and physical samples | Partial; physical test required |
| V-10 | Label durability | Test exact label, adhesive, ribbon, printer and hospital disinfectants | Product specs and documented cleaning/abrasion test | Not verified |
| V-11 | Arabic/English and RTL | Check screens, forms, errors, dates, exports and mixed-direction identifiers | Manual test record/screenshots | Not verified |
| V-12 | Accessibility | Keyboard navigation, focus, labels, contrast, errors, zoom and screen reader checks | WCAG 2.2 AA evaluation report | Not verified |
| V-13 | Data minimisation/retention | Inspect schema, logs, exports and backups for unnecessary personal/clinical data | Data inventory and retention approval | In progress |
| V-14 | Input validation/robustness | Malformed JSON, oversized values, invalid IDs, injection probes, concurrency and DB errors | Automated tests and scan results | Partial |
| V-15 | AI quality and safety | Representative documented dataset; provenance, uncertainty, missing-data and human review | Evaluation report, dataset/model/prompt version | Not verified; current MVP has no external AI model |
| V-16 | AI prompt injection/data leakage | Adversarial documents, untrusted instructions, cross-department retrieval and secret exfiltration | Threat-test report and remediation | Not implemented / not verified |
| V-17 | Independent security review | Independent application/deployment assessment before production exposure | Signed report and tracked remediation | Not performed |
| V-18 | Legal/regulatory readiness | Written jurisdiction-specific review and required customer/regulator approvals | Signed legal review and official correspondence | External review required |

## Release decision
The release owner must review applicable gates, unresolved defects, accepted risks, deployment configuration and hospital responsibilities. Block production if a critical/high-risk security issue is open, restore is unproven, access isolation is unverified, or required legal approval is missing. CI passing alone cannot satisfy these gates.
