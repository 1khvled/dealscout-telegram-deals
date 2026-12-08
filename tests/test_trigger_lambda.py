from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import infra.aws.trigger_lambda as tl


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_trigger_skips_when_fresh_active_run_exists(monkeypatch):
    monkeypatch.setenv("REPO", "owner/repo")
    monkeypatch.setenv("WORKFLOW_FILE", "bot_cron.yml")
    monkeypatch.setenv("BRANCH", "main")

    now = datetime.now(timezone.utc)
    recent_run = {"id": 1001, "status": "in_progress", "updated_at": _iso(now - timedelta(seconds=60))}

    calls = []

    def fake_gh(path, token, method="GET", body=None):
        calls.append((method, path))
        return 200, {"workflow_runs": [recent_run]}

    with patch.object(tl, "_token", return_value="tok"), patch.object(tl, "_gh", side_effect=fake_gh):
        res = tl.handler({}, None)

    assert res == {"dispatched": False, "active_run": 1001, "status": "in_progress"}
    assert len(calls) == 1


def test_trigger_ignores_stale_ghost_queued_run_and_dispatches(monkeypatch):
    monkeypatch.setenv("REPO", "owner/repo")
    monkeypatch.setenv("WORKFLOW_FILE", "bot_cron.yml")
    monkeypatch.setenv("BRANCH", "main")

    now = datetime.now(timezone.utc)
    ghost_run = {"id": 47899663732, "status": "queued", "updated_at": _iso(now - timedelta(hours=5))}
    done_run = {"id": 47899277677, "status": "completed", "updated_at": _iso(now - timedelta(hours=5, minutes=3))}

    calls = []

    def fake_gh(path, token, method="GET", body=None):
        calls.append((method, path))
        if method == "GET":
            return 200, {"workflow_runs": [ghost_run, done_run]}
        if "/cancel" in path:
            raise RuntimeError("GitHub API 409: Cannot cancel")
        if "/dispatches" in path:
            return 204, None
        raise AssertionError(f"Unexpected call: {method} {path}")

    with patch.object(tl, "_token", return_value="tok"), patch.object(tl, "_gh", side_effect=fake_gh):
        res = tl.handler({}, None)

    assert res["dispatched"] is True
    assert res["http_status"] == 204
    assert any("/dispatches" in p for _, p in calls)


def test_trigger_scans_past_multiple_ghosts_but_respects_fresh_run(monkeypatch):
    monkeypatch.setenv("REPO", "owner/repo")
    monkeypatch.setenv("WORKFLOW_FILE", "bot_cron.yml")
    monkeypatch.setenv("BRANCH", "main")

    now = datetime.now(timezone.utc)
    ghosts = [
        {"id": 900 + i, "status": "queued", "updated_at": _iso(now - timedelta(hours=2))}
        for i in range(6)
    ]
    fresh = {"id": 999, "status": "queued", "updated_at": _iso(now - timedelta(seconds=30))}

    def fake_gh(path, token, method="GET", body=None):
        if method == "GET":
            return 200, {"workflow_runs": ghosts + [fresh]}
        if "/cancel" in path:
            return 202, None
        raise AssertionError("Should skip once fresh queued run is found")

    with patch.object(tl, "_token", return_value="tok"), patch.object(tl, "_gh", side_effect=fake_gh):
        res = tl.handler({}, None)

    assert res == {"dispatched": False, "active_run": 999, "status": "queued"}
