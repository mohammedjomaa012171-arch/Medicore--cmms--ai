# MediCore CMMS AI — Copilot Instructions

Follow the repository-wide instructions in `/AGENTS.md` and review:
- `README.md`
- `docs/TECHNICAL_AUDIT.md`
- `docs/MEDICORE_AI_ARCHITECTURE.md`
- `docs/AUTONOMOUS_DEVELOPMENT_PLAN.md`

Work in small, tested increments. Inspect before editing. Preserve the existing Python standard-library + SQLite MVP unless a documented, justified migration is approved. Keep Windows deployment support, bilingual Arabic RTL / English LTR, offline-capable core workflows, server-side authorization, CSRF, auditability, and backward-compatible API behaviour.

This product manages biomedical equipment maintenance only. Do not add patient records, clinical diagnosis/treatment, device control, or autonomous equipment safety decisions. AI recommendations must be explainable, evidence-backed, advisory, and reviewed by qualified biomedical engineering staff.

Never commit secrets or real hospital/patient data. Do not claim tests were run unless their results are observed. Follow the task order and update the progress checklist in `docs/AUTONOMOUS_DEVELOPMENT_PLAN.md`.
