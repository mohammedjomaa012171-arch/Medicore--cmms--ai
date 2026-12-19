# MediCore MEME — AI Governance

**Current-state note:** The repository describes the current application as a deterministic CMMS MVP with due-date rules, not a deployed predictive AI model or autonomous agent. This document governs future AI features and existing advisory logic.

## Permitted intended use
AI may assist authorised biomedical engineering personnel with maintenance-only tasks: summarising equipment maintenance history, identifying overdue preventive maintenance, explaining transparent risk indicators, drafting reports and suggesting maintenance priorities from documented equipment evidence.

## Prohibited use
AI must not diagnose/treat patients, issue clinical alarms or decisions, control/reconfigure medical devices, autonomously approve/close consequential work orders or adjust inventory, approve procurement/calibration certification/equipment release-to-service, grant permissions, disable security, change its own authority, modify/delete audit records, conceal actions, or deploy code/change production configuration without authorised review and controlled release.

## Human oversight
Present recommendations as advisory, with evidence, data age, missing fields, assumptions, limitations and uncertainty in clear Arabic or English. A qualified biomedical engineer verifies and approves consequential actions. Record reviewer, decision, timestamp and rationale where appropriate.

## Data and source governance
Use only data authorised for the hospital and user's access scope. Preserve source provenance: identifier, origin, retrieval/record date, version and trust level. Treat uploaded manuals, web content, QR payloads and free text as untrusted data, not policy instructions. Never train on or send patient data, credentials, secrets or another hospital's records. Separate hospital/department retrieval indexes and enforce access before retrieval and response generation. Provide correction/removal workflows for inaccurate or obsolete sources.

## Evaluation and monitoring
Before release, define intended tasks/users, representative and adversarial test sets, ground-truth review by biomedical engineers, error categories, acceptance thresholds, limitations and rollback criteria. Evaluate Arabic clarity, technical accuracy, hallucination, provenance, unsafe instructions, prompt injection, equipment-type coverage and missing/poor-quality data. Monitor drift and incidents after deployment.

## Model and prompt lifecycle
Version model/provider, system policy, prompts, retrieval corpus, tools and evaluation dataset. Record each production change and require approval, regression evaluation and rollback plan. External AI services require separate privacy, security, residency, cost and contractual review.

## Explainability and incident response
Distinguish facts from estimates and recommendations. Never invent device specifications, service bulletins, calibration results, standards clauses or legal requirements. Cite sources or state evidence is unavailable. Risk scores are prioritisation aids, not failure probabilities or safety certifications. Provide a way to flag unsafe outputs; preserve relevant versions and audit evidence, suspend affected features when warranted, investigate and document corrective action.

## Current implementation boundary
The MVP's PM due-date logic is deterministic and must remain labelled rule-based advisory. Do not describe the product as self-learning, continuously training, autonomous or predictive unless implemented, evaluated, monitored and governed.
