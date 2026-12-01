---
trigger: always_on
description: The Telegram schedule is owned by AWS EventBridge Scheduler. Never re-add a PC trigger and never run a second scheduler.
---

# AWS Scheduling Ownership (since 2026-12-01)

## What runs where

- **Scheduling**: AWS EventBridge Scheduler -> Lambda -> GitHub `workflow_dispatch`.
  - Scheduler: `dealscout-trigger-schedule`, `rate(3 minutes)`, Region eu-north-1, ENABLED.
  - Lambda: `dealscout-trigger` (python3.12, 128 MB, 30 s timeout, no reserved concurrency).
  - It dispatches `bot_cron.yml` on `main`, and skips when the latest run is queued / in_progress / waiting / requested / pending.
- **Execution**: GitHub Actions. Unchanged. `infra/aws/` (the full Lambda runtime) is still **built but NOT deployed**.
- **The owner's PC**: nothing runs. Do not restore anything there.

## Hard rules

1. **Never re-add a local trigger.** A `pc_auto_trigger.py` daemon used to run on the owner's Windows PC. On 2026-12-01 the process, both Startup-folder shortcuts (`AliExpress_Bot_Trigger.vbs`, `trigger_deals_on_boot.vbs`) and the `HKCU\...\Run` value `DealScoutBotTrigger` were removed. Do not recreate any of them, and do not add a Task Scheduler entry or a cron-job.org job.
2. **Never add a second scheduler.** The Lambda already skips when a run is active, so a duplicate trigger produces queue pile-ups rather than extra posts.
3. **`DEALSCOUT_RUNTIME=aws` is a repository variable.** While set, `bot_cron.yml` skips scheduled runs and only `workflow_dispatch` executes. Do not delete it unless you are deliberately handing scheduling back to GitHub. Deleting it does not break manual runs.
4. **Never set `ReservedConcurrentExecutions` on a Lambda here.** This account's concurrency limit is 5, so reserving even 1 fails with "decreases account's UnreservedConcurrentExecution below its minimum value of [5]". `infra/aws/template.yaml` still contains that property and will fail as written.
5. **The trigger token lives in AWS Secrets Manager** as `dealscout/github-dispatch`. It is currently a `gho_` OAuth token from the `gh` CLI, shared with the Koora trigger. If revoked, posting stops silently. Prefer a fine-grained PAT with **Actions: write**.

## Verify

    aws scheduler get-schedule --name dealscout-trigger-schedule --region eu-north-1 --query '[State,ScheduleExpression]' --output text
    aws logs tail /aws/lambda/dealscout-trigger --since 15m --region eu-north-1
    gh run list --repo 1khvled/dealscout-telegram-deals --workflow bot_cron.yml --limit 5 --json event,conclusion

Healthy: every recent run is `workflow_dispatch`, and the Lambda log alternates `dispatched ... HTTP 204` with `skip: run ... is in_progress`. A `schedule` event in the run list means the repo variable was removed.

## Rollback

- Back to GitHub cron: delete the repository variable `DEALSCOUT_RUNTIME`.
- Stop AWS entirely: delete the EventBridge schedule. The Lambda, both IAM roles and the secret can then be removed. Nothing in the repo needs to change.
