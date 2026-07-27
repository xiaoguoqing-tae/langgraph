from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_complete_demo_workflow() -> None:
    created = client.post(
        "/api/runs",
        json={
            "profile": {
                "account_name": "测试账号",
                "niche": "职场穿搭",
                "target_audience": "初入职场女性",
                "persona": "具体而温柔",
                "tone": "真诚",
                "knowledge": "基础款穿搭",
                "forbidden_claims": "不编造体验",
                "trend_window_days": 7,
            }
        },
    )
    assert created.status_code == 200
    run = created.json()
    assert run["stage"] == "select_type"
    assert len(run["trend_types"]) >= 4

    typed = client.post(
        f"/api/runs/{run['run_id']}/type",
        json={"mode": "recommended", "type_id": run["trend_types"][0]["type_id"]},
    )
    assert typed.status_code == 200
    run = typed.json()
    assert run["stage"] == "select_notes"
    assert len(run["candidate_notes"]) == 8

    generated = client.post(
        f"/api/runs/{run['run_id']}/notes",
        json={"note_ids": [run["candidate_notes"][0]["note_id"], run["candidate_notes"][1]["note_id"]]},
    )
    assert generated.status_code == 200
    run = generated.json()
    assert run["stage"] == "completed"
    assert len(run["draft"]["title_options"]) == 5
    assert run["review"]["originality"] >= 80
