"""
Resilient AWS Lambda dispatcher for DealScout GitHub Actions (`bot_cron.yml`).

Guards against orphaned/ghost GitHub runs stuck in `queued` (or hung `in_progress`)
by ignoring and best-effort cancelling any active run older than `STALE_RUN_SECONDS`,
so a single wedged GitHub run can never halt publishing.
"""

from datetime import datetime, timezone
import json
import os
import urllib.error
import urllib.request

API = "https://api.github.com"
ACTIVE = {"queued", "in_progress", "waiting", "requested", "pending"}
STALE_RUN_SECONDS = 600


def _token():
    import boto3
    client = boto3.client("secretsmanager")
    payload = client.get_secret_value(SecretId=os.environ["SECRET_ARN"])
    return json.loads(payload["SecretString"])["GITHUB_TOKEN"]


def _gh(path, token, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "dealscout-aws-trigger")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw.strip() else None)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"GitHub API {exc.code} on {path}: {detail}")


def _run_age_seconds(run, now):
    raw_ts = run.get("updated_at") or run.get("created_at")
    if not raw_ts:
        return 0.0
    try:
        dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        return max(0.0, (now - dt).total_seconds())
    except ValueError:
        return 0.0


def handler(event, context):
    repo = os.environ["REPO"]
    workflow = os.environ["WORKFLOW_FILE"]
    branch = os.environ.get("BRANCH", "main")
    token = _token()
    now = datetime.now(timezone.utc)

    _, runs = _gh(f"/repos/{repo}/actions/workflows/{workflow}/runs?per_page=15", token)
    items = (runs or {}).get("workflow_runs") or []
    for run in items:
        status_val = run.get("status")
        if status_val not in ACTIVE:
            continue
        age_sec = _run_age_seconds(run, now)
        if age_sec < STALE_RUN_SECONDS:
            print(f"skip: run {run.get('id')} is {status_val} ({int(age_sec)}s old)")
            return {"dispatched": False, "active_run": run.get("id"), "status": status_val}
        print(f"stale: ignoring stuck run {run.get('id')} in '{status_val}' for {int(age_sec)}s")
        try:
            _gh(f"/repos/{repo}/actions/runs/{run.get('id')}/cancel", token, "POST")
        except Exception as exc:
            print(f"stale cancel ignored for {run.get('id')}: {exc}")

    status, _ = _gh(
        f"/repos/{repo}/actions/workflows/{workflow}/dispatches",
        token,
        "POST",
        {"ref": branch},
    )
    print(f"dispatched {workflow} on {branch}: HTTP {status}")
    return {"dispatched": True, "http_status": status, "branch": branch}
