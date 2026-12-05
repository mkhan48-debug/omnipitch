from __future__ import annotations

import json
from hashlib import sha256

import pytest
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Membership, Role, User, Workspace
from app.seed import DECISION_ID, MATCH_ID, USER_ID, WORKSPACE_ID, seed_synthetic_fixture
from fastapi.testclient import TestClient
from omnipitch_worker.database_runner import DatabaseWorker


@pytest.fixture()
def client() -> TestClient:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_synthetic_fixture(db)
    with TestClient(app) as test_client:
        yield test_client


def test_health_matches_frames_and_request_id(client: TestClient) -> None:
    health = client.get("/api/v1/health", headers={"X-Request-ID": "test-request"})
    assert health.status_code == 200
    assert health.headers["X-Request-ID"] == "test-request"
    matches = client.get("/api/v1/matches", params={"workspace_id": WORKSPACE_ID})
    assert matches.status_code == 200
    assert matches.json()["total"] == 1
    frames = client.get(
        f"/api/v1/matches/{MATCH_ID}/frames",
        params={"period": 1, "start_ms": 1_864_000, "end_ms": 1_864_300},
    )
    assert frames.status_code == 200
    assert frames.json()["count"] == 4
    assert len(frames.json()["frames"][0]["entities"]) == 23


def test_frame_window_is_bounded(client: TestClient) -> None:
    response = client.get(
        f"/api/v1/matches/{MATCH_ID}/frames",
        params={"period": 1, "start_ms": 0, "end_ms": 40_000},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "frame_window_too_large"


def test_cross_tenant_resource_is_not_disclosed(client: TestClient) -> None:
    with SessionLocal() as db:
        db.add_all(
            [
                Workspace(id="other-workspace", name="Other", retention_policy={}),
                User(id="intruder", subject="dev-intruder"),
                Membership(id="intruder-membership", workspace_id="other-workspace", user_id="intruder", role=Role.OWNER),
            ]
        )
        db.commit()
    response = client.get(f"/api/v1/matches/{MATCH_ID}", headers={"Authorization": "Bearer dev-intruder"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "resource_not_found"


def test_import_is_idempotent_and_requires_internal_object_key(client: TestClient) -> None:
    payload = {
        "provider": "skillcorner_open_data",
        "source_match_id": "1996435",
        "source_hash": "a" * 64,
        "source_asset_key": "uploads/1996435/bundle.json",
        "schema_version": "skillcorner-open-2026-11",
        "kickoff_utc": "2025-02-01T06:00:00Z",
        "home_team": "Sydney FC",
        "away_team": "Adelaide United",
        "attribution": "SkillCorner Open Data",
        "authorized": True,
        "terms_confirmed": True,
    }
    headers = {"Idempotency-Key": "same-import"}
    first = client.post(f"/api/v1/workspaces/{WORKSPACE_ID}/imports", json=payload, headers=headers)
    second = client.post(f"/api/v1/workspaces/{WORKSPACE_ID}/imports", json=payload, headers=headers)
    assert first.status_code == 202
    assert second.json()["job_id"] == first.json()["job_id"]
    assert second.json()["reused"] is True
    payload["source_asset_key"] = "https://untrusted.example/data"
    assert client.post(f"/api/v1/workspaces/{WORKSPACE_ID}/imports", json=payload).status_code == 422


def test_decision_abstention_and_scenario_gate(client: TestClient) -> None:
    decision = client.get(f"/api/v1/decisions/{DECISION_ID}")
    assert decision.status_code == 200
    assert decision.json()["metrics"]["visibility"]["status"] == "insufficient_data"
    response = client.post(
        f"/api/v1/decisions/{DECISION_ID}/scenarios",
        json={"changed_observation": {"scan_angle_deg": 30}},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "capability_unavailable"


def test_bookmark_assignment_attempt_flow(client: TestClient) -> None:
    bookmark = client.post(
        "/api/v1/bookmarks",
        json={
            "workspace_id": WORKSPACE_ID,
            "match_id": MATCH_ID,
            "decision_id": DECISION_ID,
            "sequence_start_ms": 1_864_000,
            "sequence_end_ms": 1_870_000,
            "tags": ["awareness"],
        },
    )
    assert bookmark.status_code == 201
    assignment = client.post(
        "/api/v1/assignments",
        json={"workspace_id": WORKSPACE_ID, "bookmark_id": bookmark.json()["id"], "assignee_id": USER_ID, "prompt": "Choose an option."},
    )
    assert assignment.status_code == 201
    attempt = client.post(
        f"/api/v1/assignments/{assignment.json()['id']}/attempts",
        json={"selected_action": {"type": "pass", "receiver_id": "home-11"}, "response_time_ms": 2300},
    )
    assert attempt.status_code == 201


def test_worker_runs_seeded_scenario_and_report(client: TestClient, tmp_path, monkeypatch) -> None:
    scenario_response = client.post(
        f"/api/v1/decisions/{DECISION_ID}/scenarios",
        json={"changed_action": {"type": "ground_pass", "receiver_id": "home-11"}, "rollout_count": 8, "seed": 77},
        headers={"Idempotency-Key": "scenario-worker-test"},
    )
    assert scenario_response.status_code == 202
    worker = DatabaseWorker("test-worker")
    assert worker.run_once(scenario_response.json()["job_id"])
    scenario = client.get(f"/api/v1/scenarios/{scenario_response.json()['scenario_id']}")
    assert scenario.json()["status"] == "succeeded"
    assert scenario.json()["result_summary"]["seed"] == 77
    assert scenario.json()["result_summary"]["estimate_type"] == "simulated"

    monkeypatch.setenv("OMNIPITCH_ARTIFACT_DIR", str(tmp_path / "artifacts"))
    report_response = client.post(
        "/api/v1/reports",
        json={"workspace_id": WORKSPACE_ID, "report_type": "evidence_html", "filters": {}, "version": "report-test"},
        headers={"Idempotency-Key": "report-worker-test"},
    )
    assert report_response.status_code == 202
    assert worker.run_once(report_response.json()["job_id"])
    report = client.get(f"/api/v1/reports/{report_response.json()['report_id']}")
    assert report.json()["status"] == "succeeded"
    artifact = client.get(f"/api/v1/reports/{report_response.json()['report_id']}/artifact")
    assert artifact.status_code == 200
    assert "OMNIPITCH" in artifact.text


def test_authorized_skillcorner_bundle_imports_end_to_end(client: TestClient, tmp_path, monkeypatch) -> None:
    staging = tmp_path / "staging"
    bundle_dir = staging / "skillcorner" / "4242"
    bundle_dir.mkdir(parents=True)
    match_name = "4242_match.json"
    tracking_name = "4242_tracking_extrapolated.jsonl"
    events_name = "4242_dynamic_events.csv"
    metadata = {
        "date_time": "2026-07-18T15:00:00Z",
        "home_team": {"short_name": "Home Test"},
        "away_team": {"short_name": "Away Test"},
        "competition_edition": {"name": "Provider Test League"},
        "players": [
            {"id": 7, "team_player_id": 7007, "team_id": 1, "number": 7, "player_role": {"acronym": "CM"}, "playing_time": {"by_period": []}},
            {"id": 8, "team_player_id": 8008, "team_id": 2, "number": 8, "player_role": {"acronym": "CB"}, "playing_time": {"by_period": []}},
        ],
    }
    tracking = [
        {"frame": 1, "timestamp": "00:00:00.10", "period": 1, "player_data": [{"x": 1.0, "y": 2.0, "player_id": 7, "is_detected": True}, {"x": 4.0, "y": 5.0, "player_id": 8, "is_detected": True}], "ball_data": {"x": 1.2, "y": 2.1, "z": 0.0, "is_detected": True}},
        {"frame": 2, "timestamp": "00:00:00.20", "period": 1, "player_data": [{"x": 1.1, "y": 2.1, "player_id": 7, "is_detected": True}, {"x": 4.1, "y": 5.1, "player_id": 8, "is_detected": False}], "ball_data": {"x": 1.4, "y": 2.2, "z": 0.0, "is_detected": True}},
    ]
    (bundle_dir / match_name).write_text(json.dumps(metadata), encoding="utf-8")
    (bundle_dir / tracking_name).write_text("\n".join(json.dumps(row) for row in tracking) + "\n", encoding="utf-8")
    (bundle_dir / events_name).write_text(
        "event_id,period,time_start,time_end,event_type,player_id,player_targeted_id,pass_outcome,end_type\n"
        "evt-1,1,00:00:00.10,00:00:00.20,pass,7,8,complete,\n",
        encoding="utf-8",
    )
    files = {
        name: sha256((bundle_dir / name).read_bytes()).hexdigest()
        for name in (match_name, tracking_name, events_name)
    }
    bundle_hash = sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    descriptor = {
        "schema": "skillcorner-open-bundle-v1",
        "provider_match": {"id": 4242, "date_time": metadata["date_time"], "home_team": metadata["home_team"], "away_team": metadata["away_team"]},
        "match_file": match_name,
        "tracking_file": tracking_name,
        "events_file": events_name,
        "files": files,
        "bundle_sha256": bundle_hash,
        "attribution": "SkillCorner Open Data test-compatible fixture",
    }
    (bundle_dir / "bundle.json").write_text(json.dumps(descriptor), encoding="utf-8")
    monkeypatch.setenv("OMNIPITCH_UPLOAD_STAGING_DIR", str(staging))
    response = client.post(
        f"/api/v1/workspaces/{WORKSPACE_ID}/imports",
        json={
            "provider": "skillcorner_open_data",
            "source_match_id": "4242",
            "source_hash": bundle_hash,
            "source_asset_key": "skillcorner/4242/bundle.json",
            "schema_version": descriptor["schema"],
            "kickoff_utc": metadata["date_time"],
            "competition": "Provider Test League",
            "home_team": "Home Test",
            "away_team": "Away Test",
            "attribution": descriptor["attribution"],
            "authorized": True,
            "terms_confirmed": True,
        },
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    assert DatabaseWorker("import-test-worker").run_once(job_id)
    job = client.get(f"/api/v1/jobs/{job_id}").json()
    assert job["status"] == "succeeded"
    assert job["result"]["tracking_samples"] == 6
    match_id = job["result"]["match_id"]
    match = client.get(f"/api/v1/matches/{match_id}").json()
    assert match["capabilities"] == ["tracking", "events"]
    assert match["quality_summary"]["position_coverage"] == 1.0
    frames = client.get(f"/api/v1/matches/{match_id}/frames", params={"period": 1, "start_ms": 0, "end_ms": 1000}).json()
    assert frames["count"] == 2
    events = client.get(f"/api/v1/matches/{match_id}/events").json()
    assert events["total"] == 1
    assert events["items"][0]["event_type"] == "pass"
