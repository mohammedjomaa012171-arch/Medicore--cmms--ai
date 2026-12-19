# MediCore MEME — Software Lifecycle and Change Control

## Lifecycle baseline
Use a documented, risk-based lifecycle informed by ISO/IEC/IEEE 12207. This is an engineering process baseline, not a certification claim.

## Requirements and traceability
Each material feature/control needs a unique requirement ID, intended user/value, safety/security/privacy/jurisdiction impact, acceptance criteria, failure behaviour, linked design decision, implementation change, test and evidence, named owner and review status. Maintain traceability from requirement through code, tests, release notes and operations.

## Design and review
Record architecture decisions and data-flow diagrams. Review trust boundaries, roles, department/hospital isolation, integrations and failure modes. Threat-model authentication, authorization, exports, QR resolution, file handling, updates and AI retrieval. Keep the maintenance-only intended purpose explicit.

## Secure implementation
Use peer review for authentication, permissions, migrations, audit, exports and AI changes. Prefer small reversible changes; avoid broad rewrites without compatibility tests. Validate input and enforce domain invariants server-side. Do not weaken CI checks to make changes pass. Keep secrets and production data out of commits, fixtures and logs.

## Testing and verification
Use unit, integration, API authorization, migration, regression, accessibility, Windows installation, backup/restore and security tests according to risk. A passing unit suite is not a penetration test or regulatory approval. Record environment, version, test data, result, reviewer and unresolved defects.

## Dependencies and supply chain
Maintain an SBOM for releases where feasible. Pin dependencies, monitor vulnerabilities and licences, review update impact and record build provenance. Do not add a third-party AI provider or paid dependency without product, privacy, security and cost approval.

## Release and change management
Use a dedicated branch and pull request for compliance work. Require review and CI before merge; no automatic merge to main. Version releases and publish change notes, supported environment, known limitations and rollback instructions. Back up data before schema changes; test migration and rollback against representative copies. Maintain secure update and recovery procedures for Windows deployments.

## Defects, incidents and end of life
Prioritise vulnerabilities and safety-relevant defects; assign owners and due dates; document mitigations and closure evidence. Define incident escalation, customer communication, supported-version policy, data export and secure retirement.

## AI change control
Version models, prompts, retrieval corpus, tools and evaluation datasets. Require offline evaluation and human review before deployment changes. AI must not autonomously merge code, modify access-control policy, erase audit evidence or deploy production changes.
