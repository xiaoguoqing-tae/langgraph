import asyncio
from types import SimpleNamespace

from app.content_generator import ContentGenerator


def test_trend_types_use_only_real_sample_metrics() -> None:
    samples = [
        {"note_id": "note-1", "viral_score": 96},
        {"note_id": "note-2", "viral_score": 84},
        {"note_id": "note-3", "viral_score": 72},
    ]
    result = {
        "types": [
            {
                "name": "通勤公式",
                "description": "可复用的搭配方法",
                "audience_need": "快速完成通勤搭配",
                "keywords": ["通勤", "公式"],
                "hook_patterns": ["三步完成"],
                "structure_patterns": ["问题-步骤-总结"],
                "sample_note_ids": ["note-1", "note-2", "invented-note"],
            },
            {
                "name": "避坑清单",
                "description": "常见错误和替代方案",
                "audience_need": "减少试错",
                "keywords": ["避坑"],
                "hook_patterns": ["别再这样穿"],
                "structure_patterns": ["错误-原因-替代"],
                "sample_note_ids": ["note-3"],
            },
        ]
    }

    trend_types = ContentGenerator._finalize_trend_types(
        {"niche": "职场穿搭"},
        samples,
        result,
    )

    assert len(trend_types) == 2
    assert trend_types[0]["trend_score"] == 90
    assert trend_types[0]["sample_count"] == 2
    assert trend_types[0]["source"] == "xiaohongshu-mcp+llm"
    assert trend_types[0]["sample_note_ids"] == ["note-1", "note-2"]


def test_feed_fallback_types_are_adapted_to_account_profile() -> None:
    samples = [
        {
            "note_id": "feed-1",
            "viral_score": 96,
            "retrieval_mode": "feed_fallback",
        },
        {
            "note_id": "feed-2",
            "viral_score": 88,
            "retrieval_mode": "feed_fallback",
        },
    ]
    result = {
        "types": [
            {
                "name": "反差冲突",
                "description": "通用推荐流里的冲突内容",
                "audience_need": "看热闹",
                "keywords": ["反差", "冲突"],
                "hook_patterns": ["没想到"],
                "structure_patterns": ["冲突-解释-结论"],
                "sample_note_ids": ["feed-1"],
            },
            {
                "name": "清单合集",
                "description": "通用推荐流里的清单内容",
                "audience_need": "收藏",
                "keywords": ["清单"],
                "hook_patterns": ["一次讲清"],
                "structure_patterns": ["问题-清单-总结"],
                "sample_note_ids": ["feed-2"],
            },
        ]
    }

    trend_types = ContentGenerator._finalize_trend_types(
        {
            "niche": "男生穿搭",
            "persona": "实用穿搭顾问",
            "target_audience": "穿搭新手男生",
        },
        samples,
        result,
    )

    assert all(item["name"].startswith("男生穿搭｜") for item in trend_types)
    assert all("实用穿搭顾问" in item["description"] for item in trend_types)
    assert all(item["audience_need"] == "穿搭新手男生" for item in trend_types)
    assert all(item["keywords"][0] == "男生穿搭" for item in trend_types)
    assert all(item["source"] == "xiaohongshu-mcp-feed+llm" for item in trend_types)


def test_finalize_draft_flattens_structured_model_fields() -> None:
    draft = ContentGenerator._finalize_draft(
        {
            "title_options": [
                {"title": "标题一", "reason": "高点击"},
                {"title": "标题二"},
            ],
            "cover_options": {"options": [{"text": "封面一"}, {"text": "封面二"}]},
            "body": {
                "opening": "开头钩子",
                "sections": [
                    {"heading": "第一部分", "content": "正文内容"},
                    {"heading": "第二部分", "content": "更多内容"},
                ],
            },
            "storyboard": [
                {"scene": "封面", "copy": "封面文案"},
                {"scene": "细节图", "description": "展示单品"},
            ],
            "tags": [{"tag": "男生穿搭"}, "#通勤穿搭"],
            "cta": {"text": "你更喜欢哪一套？"},
            "strategies": [
                {"title": "开头", "detail": "先给结论"},
                {"strategy": "短段落提升阅读节奏"},
            ],
        }
    )

    assert draft["title_options"] == ["标题一", "标题二"]
    assert draft["cover_options"] == ["封面一", "封面二"]
    assert "第一部分\n\n正文内容" in draft["body"]
    assert draft["storyboard"][0] == "封面：封面文案"
    assert draft["tags"] == ["男生穿搭", "通勤穿搭"]
    assert draft["cta"] == "你更喜欢哪一套？"
    assert draft["strategies"][0] == "开头：先给结论"


def test_finalize_draft_uses_titles_when_cover_options_are_missing() -> None:
    draft = ContentGenerator._finalize_draft(
        {
            "titles": ["标题一", "标题二", "标题三", "标题四"],
            "body": "完整正文",
        }
    )

    assert draft["title_options"] == ["标题一", "标题二", "标题三", "标题四"]
    assert draft["cover_options"] == ["标题一", "标题二", "标题三"]
    assert draft["selected_cover"] == "标题一"


def test_finalize_draft_limits_generated_title_candidates() -> None:
    long_title = "12345678901234567890extra"

    draft = ContentGenerator._finalize_draft(
        {
            "title_options": [long_title, "short title"],
            "selected_title": long_title,
            "body": "publishable body",
        }
    )

    assert draft["title_options"] == ["12345678901234567890", "short title"]
    assert draft["selected_title"] == "12345678901234567890"
    assert draft["publish_payload"]["title"] == "12345678901234567890"
    assert all(len(title) <= 20 for title in draft["title_options"])


def test_unwraps_nested_generated_draft() -> None:
    result = ContentGenerator._unwrap_draft_payload(
        {"post": {"title": "嵌套标题", "body": "嵌套正文"}}
    )

    assert result == {"title": "嵌套标题", "body": "嵌套正文"}


def test_optimize_finalizes_structured_model_response() -> None:
    generator = ContentGenerator(SimpleNamespace(llm_mode="api", llm_api_key="test"))

    async def fake_chat_json(system_prompt: str, payload: dict) -> dict:
        assert payload["review_issues"][0]["title"] == "缩短开头"
        assert payload["current_draft"]["body"] == "用户修改后的正文"
        return {
            "draft": {
                "body": {"opening": "直接给结论", "detail": "保留有效信息"},
                "cta": {"text": "你会怎么搭？"},
                "strategies": [{"title": "开头", "detail": "缩短铺垫"}],
            }
        }

    generator._chat_json = fake_chat_json
    optimized = asyncio.run(
        generator.optimize(
            {"niche": "职场穿搭"},
            {"name": "通勤公式"},
            {
                "title_options": ["保留标题"],
                "cover_options": ["保留封面"],
                "body": "用户修改后的正文",
                "storyboard": ["保留分镜"],
                "tags": ["职场穿搭"],
            },
            [{"level": "suggestion", "title": "缩短开头", "detail": "更快进入主题"}],
            [{"title": "参考标题", "text": "参考正文", "tags": ["通勤"]}],
        )
    )

    assert optimized["title_options"] == ["保留标题"]
    assert optimized["cover_options"] == ["保留封面"]
    assert optimized["storyboard"] == ["保留分镜"]
    assert optimized["tags"] == ["职场穿搭"]
    assert optimized["body"] == "直接给结论\n\n保留有效信息"
    assert optimized["publish_payload"]["status"] == "ready_for_review"


def test_source_images_are_reused_with_traceable_page_metadata() -> None:
    notes = [
        {
            "note_id": "note-a",
            "title": "参考笔记 A",
            "url": "https://www.xiaohongshu.com/explore/note-a",
            "cover_url": "https://example.com/a-0.jpg",
            "image_urls": [
                "https://example.com/a-0.jpg",
                "https://example.com/a-1.jpg",
            ],
        },
        {
            "note_id": "note-b",
            "title": "参考笔记 B",
            "url": "https://www.xiaohongshu.com/explore/note-b",
            "cover_url": "https://example.com/b-0.jpg",
            "image_urls": ["https://example.com/b-0.jpg"],
        },
    ]
    draft = ContentGenerator._attach_source_images(
        {
            "title_options": ["新标题"],
            "cover_options": ["新封面"],
            "body": "新正文",
            "visual_pages": [
                {
                    "image_key": "note-a:0",
                    "role": "封面",
                    "overlay_text": "新封面叠字",
                    "caption": "新文章配文",
                    "layout": "文字置底",
                    "image_url": "https://invalid.example.com/replaced.jpg",
                }
            ],
        },
        notes,
    )
    finalized = ContentGenerator._finalize_draft(draft)

    assert finalized["publish_payload"]["images"] == [
        "https://example.com/a-0.jpg",
        "https://example.com/b-0.jpg",
        "https://example.com/a-1.jpg",
    ]
    assert finalized["visual_pages"][0]["overlay_text"] == "新封面叠字"
    assert finalized["visual_pages"][0]["image_url"] == "https://example.com/a-0.jpg"
    assert finalized["visual_pages"][0]["source_image_index"] == 0
    assert finalized["visual_pages"][2]["source_image_index"] == 1
