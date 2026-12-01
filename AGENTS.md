# AGENTS.md

Project rules live in `GEMINI.md` and `.agents/rules/`. Read those first.

## Scheduling is on AWS, not GitHub and not the owner's PC

Since 2026-12-01, `bot_cron.yml` is dispatched by AWS EventBridge Scheduler -> `dealscout-trigger` Lambda, every 3 minutes.

- Do **not** create a PC trigger, Startup entry, Task Scheduler job, registry Run key or cron-job.org job for this repo.
- Do **not** add a second scheduler; the Lambda already skips while a run is active.
- `DEALSCOUT_RUNTIME=aws` (repository variable) disables GitHub's own cron. Leave it set.
- Never set `ReservedConcurrentExecutions` on a Lambda in this account (concurrency limit is 5, reservation fails).
- `infra/aws/` is built but **not deployed**. The live path is trigger-only.

Full detail: `.agents/rules/aws_scheduling.md`.
