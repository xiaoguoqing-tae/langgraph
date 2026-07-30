import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main, workflow
from app.content_generator import ContentGenerator


class TestContentSource:
    __test__ = False
    name = "test-mcp"

    def __init__(self) -> None:
        self.publish_calls = []

    async def check_login(self) -> dict:
        return {"connected": True, "account_name": "测试账号", "mode": self.name}

    async def get_login_qrcode(self) -> dict:
        return {"is_logged_in": True}

    async def discover_samples(self, niche: str, window_days: int) -> list[dict]:
        return [
            {
                "note_id": f"trend-note-{index}",
                "title": f"{niche}趋势样本 {index}",
                "likes": 1000 - index,
                "collects": 500 - index,
                "comments": 100 - index,
                "viral_score": 95 - index,
            }
            for index in range(8)
        ]

    async def search_notes(
        self,
        type_name: str,
        keywords: list[str],
        window_days: int,
        sample_note_ids: list[str] | None = None,
    ) -> list[dict]:
        self.last_sample_note_ids = sample_note_ids
        return [
            {
                "note_id": f"note-{index}",
                "url": f"https://www.xiaohongshu.com/explore/note-{index}",
                "title": f"测试参考笔记 {index}",
                "cover_url": f"https://example.com/cover-{index}.jpg",
                "image_urls": [
                    f"https://example.com/note-{index}-image-0.jpg",
                    f"https://example.com/note-{index}-image-1.jpg",
                ],
                "author_name": f"作者 {index}",
                "published_at": "2026-07-27",
                "likes": 1000 - index,
                "collects": 500 - index,
                "comments": 100 - index,
                "viral_score": 95 - index,
                "match_reason": "测试替身返回的真实接口结构",
                "tags": keywords,
                "text": f"参考正文 {index}",
            }
            for index in range(8)
        ]

    async def hydrate_notes(self, notes: list[dict], keywords: list[str]) -> list[dict]:
        return notes

    async def publish_image_text(
        self,
        run_id: str,
        title: str,
        content: str,
        topics: list[str],
        images: list[str],
        visibility: str,
        is_original: bool,
    ) -> dict:
        payload = {
            "run_id": run_id,
            "title": title,
            "content": content,
            "topics": topics,
            "images": images,
            "visibility": visibility,
            "is_original": is_original,
        }
        self.publish_calls.append(payload)
        return {"message": "发布成功", "feed_id": "published-note-1"}


class TestContentGenerator:
    async def discover_types(self, profile: dict, samples: list[dict]) -> list[dict]:
        return [
            {
                "type_id": f"type-{index}",
                "source": "test-mcp+llm",
                "name": f"{profile['niche']}类型{index}",
                "description": "由测试模型归纳真实接口样本",
                "audience_need": "测试用户",
                "keywords": [profile["niche"], f"关键词{index}"],
                "hook_patterns": ["测试标题"],
                "structure_patterns": ["测试结构"],
                "trend_score": 90 - index,
                "growth": None,
                "sample_count": 2,
                "sample_note_ids": [f"trend-note-{index}", f"trend-note-{index + 1}"],
            }
            for index in range(4)
        ]

    async def generate(self, profile: dict, selected_type: dict, notes: list[dict]) -> dict:
        draft = ContentGenerator._attach_source_images(
            {
                "title_options": [f"原创标题 {index}" for index in range(5)],
                "cover_options": ["封面一", "封面二", "封面三"],
                "body": "这是由测试模型替身返回的完整正文。",
                "storyboard": ["封面", "正文图"],
                "tags": ["测试话题", "原创内容"],
                "cta": "欢迎分享你的看法。",
                "strategies": ["仅用于测试模型输出协议"],
                "visual_pages": [
                    {
                        "image_key": f"{notes[0]['note_id']}:0",
                        "role": "封面",
                        "overlay_text": "封面叠字",
                    }
                ],
            },
            notes,
        )
        return ContentGenerator._finalize_draft(draft)

    async def optimize(
        self,
        profile: dict,
        selected_type: dict,
        draft: dict,
        issues: list[dict],
        notes: list[dict],
    ) -> dict:
        return ContentGenerator._finalize_draft(
            {
                **draft,
                "body": f"{draft['body']}\n\n已优化：{issues[0]['title']}",
            }
        )

    async def review(self, profile: dict, draft: dict, notes: list[dict]) -> dict:
        optimized = "已优化" in draft["body"]
        return {
            "originality": 96 if optimized else 91,
            "account_match": 97 if optimized else 93,
            "fact_risk": "low",
            "compliance_risk": "low",
            "word_count": len(draft["body"]),
            "issues": [] if optimized else [
                {
                    "level": "suggestion",
                    "title": "缩短开头",
                    "detail": "让首段更快进入主题。",
                }
            ],
        }


@pytest.fixture(autouse=True)
def real_service_test_doubles(monkeypatch: pytest.MonkeyPatch) -> None:
    source = TestContentSource()
    generator = TestContentGenerator()
    fake_settings = SimpleNamespace(
        configuration_issues=[],
        llm_mode="api",
        llm_model="test-model",
        llm_base_url="https://example.com/v1",
        llm_api_key="test-key",
        llm_config_source="env",
        llm_key_source="env",
        mcp_url="http://127.0.0.1:18060/mcp",
    )

    def configure_llm(*, model: str, base_url: str, api_key: str) -> None:
        fake_settings.llm_model = model or "test-model"
        fake_settings.llm_base_url = base_url or "https://example.com/v1"
        fake_settings.llm_api_key = api_key or "test-key"
        fake_settings.llm_config_source = "custom" if model or base_url else "env"
        fake_settings.llm_key_source = "custom" if api_key else "env"

    fake_settings.configure_llm = configure_llm
    monkeypatch.setattr(workflow, "source", source)
    monkeypatch.setattr(workflow, "generator", generator)
    monkeypatch.setattr(main, "source", source)
    monkeypatch.setattr(main, "settings", fake_settings)


client = TestClient(main.app)


def test_runtime_llm_config_uses_env_key_when_key_is_blank() -> None:
    response = client.put(
        "/api/config/llm",
        json={
            "model": "custom-model",
            "base_url": "https://custom.example.com/v1",
            "api_key": "",
        },
    )

    assert response.status_code == 200
    llm = response.json()["llm"]
    assert llm == {
        "mode": "api",
        "model": "custom-model",
        "base_url": "https://custom.example.com/v1",
        "configured": True,
        "config_source": "custom",
        "key_source": "env",
    }
    assert "api_key" not in response.json()
    assert "test-key" not in response.text


def test_complete_workflow_with_real_service_contracts() -> None:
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
    assert len(run["trend_types"]) == 4
    assert all(item["source"] == "test-mcp+llm" for item in run["trend_types"])

    typed = client.post(
        f"/api/runs/{run['run_id']}/type",
        json={"mode": "recommended", "type_id": run["trend_types"][0]["type_id"]},
    )
    assert typed.status_code == 200
    run = typed.json()
    assert run["stage"] == "select_notes"
    assert len(run["candidate_notes"]) == 8
    assert workflow.source.last_sample_note_ids == run["selected_type"]["sample_note_ids"]

    generated = client.post(
        f"/api/runs/{run['run_id']}/notes",
        json={"note_ids": [run["candidate_notes"][0]["note_id"], run["candidate_notes"][1]["note_id"]]},
    )
    assert generated.status_code == 200
    run = generated.json()
    assert run["stage"] == "completed"
    assert len(run["draft"]["title_options"]) == 5
    assert run["draft"]["publish_payload"]["platform"] == "xiaohongshu"
    assert run["draft"]["publish_payload"]["content_type"] == "image_text"
    assert run["draft"]["cta"] in run["draft"]["publish_payload"]["content"]
    assert len(run["draft"]["visual_pages"]) == 4
    assert run["draft"]["publish_payload"]["images"] == [
        "https://example.com/note-0-image-0.jpg",
        "https://example.com/note-1-image-0.jpg",
        "https://example.com/note-0-image-1.jpg",
        "https://example.com/note-1-image-1.jpg",
    ]
    assert run["draft"]["visual_pages"][0]["source_note_id"] == "note-0"
    assert run["draft"]["visual_pages"][1]["source_note_id"] == "note-1"
    assert run["review"]["originality"] == 91

    optimized = client.post(
        f"/api/runs/{run['run_id']}/optimize",
        json={
            "issue_indexes": [0],
            "draft": {**run["draft"], "body": "这是用户在编辑器中修改后的正文。"},
        },
    )
    assert optimized.status_code == 200, optimized.text
    run = optimized.json()
    assert run["stage"] == "completed"
    assert "这是用户在编辑器中修改后的正文。" in run["draft"]["body"]
    assert "已优化：缩短开头" in run["draft"]["body"]
    assert run["review"]["originality"] == 96
    assert run["review"]["issues"] == []

    publish_payload = {
        "confirmed": True,
        "title": run["draft"]["title_options"][0],
        "content": run["draft"]["publish_payload"]["content"],
        "topics": run["draft"]["tags"],
        "images": run["draft"]["publish_payload"]["images"],
    }
    unconfirmed = client.post(
        f"/api/runs/{run['run_id']}/publish",
        json={**publish_payload, "confirmed": False},
    )
    assert unconfirmed.status_code == 422
    assert workflow.source.publish_calls == []

    published = client.post(
        f"/api/runs/{run['run_id']}/publish",
        json=publish_payload,
    )
    assert published.status_code == 200, published.text
    run = published.json()
    assert run["publish_result"]["status"] == "published"
    assert run["publish_result"]["account_name"] == "测试账号"
    assert run["publish_result"]["image_count"] == 4
    assert workflow.source.publish_calls[0]["images"] == publish_payload["images"]
    assert workflow.source.publish_calls[0]["visibility"] == "公开可见"

    duplicate = client.post(
        f"/api/runs/{run['run_id']}/publish",
        json=publish_payload,
    )
    assert duplicate.status_code == 422
    assert len(workflow.source.publish_calls) == 1


def test_feed_fallback_type_runs_a_fresh_keyword_search() -> None:
    selected_type = {
        "type_id": "fallback-type",
        "source": "xiaohongshu-mcp-feed+llm",
        "name": "男生穿搭｜清单结构",
        "description": "降级推荐流提取的结构",
        "audience_need": "穿搭新手",
        "keywords": ["男生穿搭", "避坑清单"],
        "hook_patterns": [],
        "structure_patterns": [],
        "trend_score": 80,
        "growth": None,
        "sample_count": 1,
        "sample_note_ids": ["unrelated-feed-note"],
    }

    asyncio.run(
        workflow.search_type_notes(
            {
                "selected_type": selected_type,
                "profile": {"trend_window_days": 7},
            }
        )
    )

    assert workflow.source.last_sample_note_ids == []


def test_generation_can_retry_after_invalid_model_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created = client.post(
        "/api/runs",
        json={
            "profile": {
                "account_name": "重试测试账号",
                "niche": "职场穿搭",
                "target_audience": "职场新人",
                "persona": "实用顾问",
                "tone": "直接",
                "knowledge": "基础搭配",
                "forbidden_claims": "不编造体验",
                "trend_window_days": 7,
            }
        },
    )
    run = created.json()
    typed = client.post(
        f"/api/runs/{run['run_id']}/type",
        json={"mode": "recommended", "type_id": run["trend_types"][0]["type_id"]},
    )
    run = typed.json()

    original_generate = workflow.generator.generate
    attempts = 0

    async def fail_once(profile: dict, selected_type: dict, notes: list[dict]) -> dict:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise ValueError("Generated draft is missing cover_options")
        return await original_generate(profile, selected_type, notes)

    monkeypatch.setattr(workflow.generator, "generate", fail_once)
    payload = {"note_ids": [run["candidate_notes"][0]["note_id"]]}

    failed = client.post(f"/api/runs/{run['run_id']}/notes", json=payload)
    assert failed.status_code == 422

    retried = client.post(f"/api/runs/{run['run_id']}/notes", json=payload)
    assert retried.status_code == 200, retried.text
    assert retried.json()["stage"] == "completed"
    assert attempts == 2
