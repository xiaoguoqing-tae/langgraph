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
