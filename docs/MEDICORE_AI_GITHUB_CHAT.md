# MediCore AI GitHub Chat (initial safe mode)

This workflow enables a limited conversation loop from GitHub Issues. It is not the autonomous MediCore engineering agent.

## Trigger

An authenticated repository owner, member, or collaborator comments on a regular Issue with either:
- `@medicore-ai`
- `/medicore`

Pull-request conversations are ignored.

## Required repository secret

Add a repository Actions secret named `MEDICORE_MODELS_TOKEN`.

The secret must be a GitHub token authorized to use GitHub Models inference (read access to Models). Create/use a token only from the repository owner's GitHub account, grant the minimum required permission, and never paste the token into an Issue, source file, or chat comment.

In GitHub:
1. Open the repository **Settings**.
2. Open **Secrets and variables** → **Actions**.
3. Select **New repository secret**.
4. Name: `MEDICORE_MODELS_TOKEN`.
5. Value: the authorized GitHub Models token.
6. Save.

The workflow uses GitHub Actions' short-lived `GITHUB_TOKEN` only to post a reply, with `issues: write`. The model token is stored as an Actions secret and is not written to the repository.

## Current safety boundary

- Replies to comments only; does not read repository files as model context.
- Does not modify code, create commits, open pull requests, or run shell commands from user messages.
- Does not grant the model repository write access.
- Only owner/member/collaborator comments can trigger it.
- Treats issue text as untrusted input.
- Never send patient-identifiable information, credentials, or API keys.

## Verification

After merging this change and adding the secret, create a regular Issue and comment:

`@medicore-ai مرحباً، عرّف بنفسك واذكر حدود صلاحياتك الحالية.`

A successful run appears under the repository **Actions** tab and posts a comment authored by the GitHub Actions bot. If the run fails, inspect the run logs; never expose token values in logs or issue comments.

## Next engineering phase

To become the full MediCore project agent, this chat workflow must later be connected to a separately implemented MediCore engine with controlled repository read tools, explicit founder approvals, audit logs, tests, and pull-request-only code changes. This workflow alone does not create that engine.
