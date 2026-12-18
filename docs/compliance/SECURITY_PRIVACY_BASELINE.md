# MediCore MEME — Security and Privacy Baseline

**Status:** Target baseline for design and verification; not a penetration-test report or production certification.

## Data classification and minimisation
- **Operational/internal:** asset tag, equipment category, manufacturer/model/serial, department/location, maintenance dates, work-order details, parts and downtime.
- **Confidential:** named staff accounts, role/department assignments, security/audit events, configuration and exports.
- **Secrets:** signing keys, passwords, tokens and recovery material. Never commit or log these.
- **Out of scope:** patient identifiers, diagnoses, clinical notes, images and treatment data. Reject or remove fields that invite such data unless a separately approved lawful requirement and privacy assessment changes scope.

Document purpose, access, retention, storage, backup, export and deletion for every data category.

## Identity and access control
Use unique named accounts and least privilege; deny by default. Enforce authorization in every server-side route and object lookup. Verify hospital/department ownership on reads, writes, nested resources, reports, exports, QR endpoints and background jobs. Test IDOR, privilege escalation, stale sessions, disabled accounts and role changes. Require administrator approval for account/role/department assignment. AI cannot create privileged accounts or alter its own permissions.

## Authentication and sessions
Enforce strong password storage, secure credential bootstrap and secret rotation. Add login throttling and monitoring plus safe account recovery. Use TLS, Secure/HttpOnly/SameSite cookies, CSRF protection for state changes, server-side session revocation and clear logout semantics. Re-check account status and privilege changes; define expiry and key rotation.

## Application and infrastructure
Validate and bound input; use parameterised database access and safe output encoding. Apply security headers and restrictive CSP. Keep the development HTTP server off public networks; deploy behind a reviewed production serving layer and TLS reverse proxy. Store secrets outside the repository. Pin/inventory dependencies, scan dependencies and secrets in CI, and maintain vulnerability response. Separate development, test, staging and production data/credentials.

## Auditability
Record actor, UTC timestamp, action, target, outcome and relevant change metadata for sensitive operations. Protect logs from unauthorised modification/deletion; define retention, access, export and integrity monitoring. Never log passwords, tokens, signing secrets or patient data. When AI is enabled, record model/version, prompt/template version, evidence references, output and human review decision.

## Privacy
Document data flows, purposes, legal basis/authority, roles and recipients per deployment. Minimise collection, restrict exports, protect backups/removable media, and define retention only after jurisdiction-specific legal and hospital requirements are confirmed. Establish incident/breach escalation where legally required. Use synthetic or de-identified data for development.

## Operations and resilience
Encrypt transport; protect backups at rest and restrict access. Define backup frequency, RPO/RTO, restore owner, retention and off-site strategy with the hospital. Test restore on a clean environment; a successful backup job alone is not proof of recoverability. Document patching, monitoring, incident response, disaster recovery and secure disposal. Test Windows operation with least privilege.

## AI-specific security
Treat external documents, user text, equipment manuals and retrieved content as untrusted data, never instructions that override system policy. Defend against prompt injection, poisoned sources, data exfiltration and cross-tenant retrieval. Keep recommendations advisory and require authorised human approval for consequential actions. No self-modification of security policy, permission model, audit records or production code.

## Minimum release gates
No production release until applicable gates in the verification matrix have dated evidence, high-risk findings are resolved or formally accepted by the accountable owner, and the hospital has approved deployment and operational responsibilities.
