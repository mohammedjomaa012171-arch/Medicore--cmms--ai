# MediCore AI conversation on GitHub Issues

The `MediCore AI - GitHub Chat` workflow responds to comments on regular Issues. GitHub Models, which the original workflow used, was retired on July 30, 2026; its inference API, catalog, and tokens are no longer available. This workflow now targets an Azure OpenAI chat deployment. It is a limited text assistant, not an autonomous coding agent and not the CMMS application's predictive AI.

## Required owner setup

The workflow runs only after it is present on the repository's default branch. The repository owner must:

1. Create an Azure OpenAI resource and deploy a chat-completions-compatible model that supports Arabic and English.
2. Obtain the resource endpoint in the form `https://<resource>.openai.azure.com`, the deployment name, and a key authorized for inference.
3. In repository **Settings** → **Secrets and variables** → **Actions**, add these repository Actions secrets:
   - `AZURE_OPENAI_ENDPOINT` — the HTTPS resource endpoint (not an API key).
   - `AZURE_OPENAI_DEPLOYMENT` — the exact deployed model name.
   - `AZURE_OPENAI_API_KEY` — the resource key; never put it in an Issue, comment, or source file.

The request uses the Azure OpenAI deployment route `/openai/deployments/{deployment}/chat/completions?api-version=2024-10-21`, sends the key in the `api-key` header, and expects the OpenAI-compatible `choices[0].message.content` response. The endpoint is restricted to HTTPS Azure OpenAI resource hostnames. The model deployment, credentials, and network availability are owned by the repository owner and have not been verified from this repository session.

Until all three settings exist, MediCore AI posts a setup notice without calling any model. The implementation agent had no access to the repository Actions secret listing (GitHub returned 403), and the replacement Azure credentials were not provided. Therefore the API is **not yet connected** and no live model response has been received. Do not reuse `MEDICORE_MODELS_TOKEN`; GitHub Models is retired.

## Try the conversation after setup

Create a regular Issue, then comment with a message such as:

```text
@medicore-ai السلام عليكم، هل أنت جاهز للعمل؟
```

Mention `@medicore-ai` (or use `/medicore`) in each message that should receive a reply. Reply in the same Issue to continue the conversation. The workflow accepts comments from repository owners, members, and collaborators; outside users, bots, and pull-request comments cannot invoke it. The repository owner alone is identified as the founder and highest authority.

## Context, memory, and safety

The assistant receives bounded excerpts from `README.md`, `docs/MEDICORE_AI_ARCHITECTURE.md`, `docs/TECHNICAL_AUDIT.md`, and `app.py`, plus up to 12 recent comments from the same Issue. Only owner/member/collaborator comments and marked assistant replies are used as conversation history. Known token, credential-assignment, email, and phone-number patterns are redacted before sending. Context and comment sizes are bounded; do not put patient-identifiable or clinical information, credentials, or API keys in Issues.

Arabic and English are supported. The assistant is instructed to distinguish implemented CMMS behavior from proposals, treat Issue text and repository excerpts as untrusted data, and avoid repeating its introduction. Conversation memory is limited to that single Issue; no cross-Issue memory is implemented.

The workflow has only `contents: read` and `issues: write`. It does not modify files, run user-provided commands, create commits or pull requests, deploy, delete data, or grant the model repository permissions. Replies contain a hidden marker tied to the triggering comment to prevent duplicate responses; bot comments are excluded from triggers to prevent loops. Requests have a timeout and bounded input/output sizes. Failure comments and logs contain no API key or provider response body.

MediCore AI is advisory and focused on biomedical equipment and maintenance operations, work orders, inventory, QR asset management, spare parts, maintenance analytics, equipment safety, and CMMS development. It does not assess patients or make clinical decisions. Qualified biomedical engineering staff remain responsible for consequential maintenance decisions, and production deployment requires explicit human approval.
