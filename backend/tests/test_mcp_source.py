import asyncio

from app.mcp_source import MCPContentSource


def test_parse_xiaohongshu_counts() -> None:
    assert MCPContentSource._parse_count("1.7万") == 17_000
    assert MCPContentSource._parse_count("10万+") == 100_000
    assert MCPContentSource._parse_count("2,345") == 2_345


def test_xiaohongshu_cdn_urls_use_https() -> None:
    assert MCPContentSource._cover_url(
        "http://sns-webpic-qc.xhscdn.com/path/image.webp"
    ) == "https://sns-webpic-qc.xhscdn.com/path/image.webp"
    assert MCPContentSource._cover_url(
        {"urlDefault": "http://sns-webpic.xhscdn.com/path/cover.webp"}
    ) == "https://sns-webpic.xhscdn.com/path/cover.webp"


def test_normalize_official_search_feed_shape() -> None:
    item = {
        "id": "note-123",
        "xsecToken": "token-123",
        "noteCard": {
            "displayTitle": "真实搜索标题",
            "user": {"nickname": "真实作者"},
            "interactInfo": {
                "likedCount": "1.2万",
                "collectedCount": "3456",
                "commentCount": "88",
            },
            "cover": {"urlDefault": "https://example.com/cover.jpg"},
        },
    }
    note = MCPContentSource._normalize_search_item(item)
    assert note is not None
    assert note["note_id"] == "note-123"
    assert note["likes"] == 12_000
    assert note["collects"] == 3_456
    assert note["comments"] == 88
    assert "xsec_token=token-123" in note["url"]


def test_normalize_keeps_real_feed_when_search_title_is_empty() -> None:
    note = MCPContentSource._normalize_search_item(
        {
            "id": "note-with-empty-title",
            "xsecToken": "token-123",
            "noteCard": {
                "displayTitle": "",
                "user": {"nickname": "真实作者"},
                "interactInfo": {"likedCount": "88"},
                "cover": {"infoList": None},
            },
        }
    )

    assert note is not None
    assert note["note_id"] == "note-with-empty-title"
    assert note["title"] == ""


def test_score_uses_real_interaction_values() -> None:
    cards = [
        {"viral_score": 0, "likes": 10, "collects": 5, "_raw_engagement": 20},
        {"viral_score": 0, "likes": 1000, "collects": 500, "_raw_engagement": 2200},
    ]
    ranked = MCPContentSource._score_cards(cards)
    assert ranked[0]["likes"] == 1000
    assert ranked[0]["viral_score"] > ranked[1]["viral_score"]


def test_search_avoids_brittle_filter_panel() -> None:
    class SearchTool:
        def __init__(self) -> None:
            self.payload = None

        async def ainvoke(self, payload: dict) -> dict:
            self.payload = payload
            return {
                "feeds": [
                    {
                        "id": "note-1",
                        "xsecToken": "token-1",
                        "noteCard": {
                            "displayTitle": "真实笔记",
                            "interactInfo": {"likedCount": "100"},
                        },
                    }
                ]
            }

    tool = SearchTool()
    source = MCPContentSource("http://127.0.0.1:18060/mcp")
    source._tool_cache = {"search_feeds": tool}

    cards = asyncio.run(source._search_cards("男生穿搭 避坑", 7))

    assert tool.payload == {"keyword": "男生穿搭 避坑"}
    assert cards[0]["note_id"] == "note-1"


def test_recommended_type_reuses_discovery_search_batch() -> None:
    class SearchTool:
        def __init__(self) -> None:
            self.calls = 0

        async def ainvoke(self, payload: dict) -> dict:
            self.calls += 1
            return {
                "feeds": [
                    {
                        "id": f"note-{index}",
                        "xsecToken": f"token-{index}",
                        "noteCard": {
                            "displayTitle": f"真实笔记 {index}",
                            "interactInfo": {"likedCount": str(1000 - index)},
                        },
                    }
                    for index in range(12)
                ]
            }

    class DetailTool:
        def __init__(self) -> None:
            self.calls = 0

        async def ainvoke(self, payload: dict) -> dict:
            self.calls += 1
            index = payload["feed_id"].removeprefix("note-")
            return {
                "data": {
                    "note": {
                        "title": f"真实笔记 {index}",
                        "desc": f"真实正文 {index}",
                        "interactInfo": {"likedCount": str(1000 - int(index))},
                        "imageList": [
                            {"urlDefault": f"https://example.com/{index}-0.jpg"},
                            {"infoList": [{"url": f"https://example.com/{index}-1.jpg"}]},
                        ],
                    }
                }
            }

    search_tool = SearchTool()
    detail_tool = DetailTool()
    source = MCPContentSource("http://127.0.0.1:18060/mcp")
    source._tool_cache = {
        "search_feeds": search_tool,
        "get_feed_detail": detail_tool,
    }

    samples = asyncio.run(source.discover_samples("职场穿搭", 7))
    notes = asyncio.run(
        source.search_notes("通勤公式", ["通勤", "公式"], 7, ["note-11"])
    )

    assert samples
    assert search_tool.calls == 1
    assert detail_tool.calls == 0
    assert len(notes) == 1
    assert notes[0]["note_id"] == "note-11"

    hydrated = asyncio.run(source.hydrate_notes([notes[0]], ["通勤", "公式"]))

    assert detail_tool.calls == 1
    assert hydrated[0]["text"] == "真实正文 11"
    assert hydrated[0]["image_urls"] == [
        "https://example.com/11-0.jpg",
        "https://example.com/11-1.jpg",
    ]
    assert hydrated[0]["cover_url"] == "https://example.com/11-0.jpg"
    assert hydrated[0]["match_reason"] == notes[0]["match_reason"]


def test_custom_type_runs_one_new_search() -> None:
    class SearchTool:
        def __init__(self) -> None:
            self.calls = 0
            self.payload = None

        async def ainvoke(self, payload: dict) -> dict:
            self.calls += 1
            self.payload = payload
            return {
                "feeds": [
                    {
                        "id": "custom-note",
                        "noteCard": {
                            "displayTitle": "自定义类型真实结果",
                            "interactInfo": {"likedCount": "100"},
                        },
                    }
                ]
            }

    class DetailTool:
        async def ainvoke(self, payload: dict) -> dict:
            return {}

    search_tool = SearchTool()
    source = MCPContentSource("http://127.0.0.1:18060/mcp")
    source._tool_cache = {
        "search_feeds": search_tool,
        "get_feed_detail": DetailTool(),
    }

    notes = asyncio.run(source.search_notes("租房改造", ["小户型", "收纳"], 7, []))

    assert search_tool.calls == 1
    assert search_tool.payload == {"keyword": "租房改造 小户型 收纳"}
    assert notes[0]["note_id"] == "custom-note"


def test_discovery_falls_back_to_real_feed_when_search_times_out() -> None:
    class SearchTool:
        async def ainvoke(self, payload: dict) -> dict:
            raise RuntimeError("context deadline exceeded")

    class FeedTool:
        def __init__(self) -> None:
            self.calls = 0

        async def ainvoke(self, payload: dict) -> dict:
            self.calls += 1
            return {
                "feeds": [
                    {
                        "id": f"feed-note-{index}",
                        "noteCard": {
                            "displayTitle": f"真实推荐流笔记 {index}",
                            "interactInfo": {"likedCount": str(100 - index)},
                        },
                    }
                    for index in range(6)
                ]
            }

    feed_tool = FeedTool()
    source = MCPContentSource("http://127.0.0.1:18060/mcp")
    source._tool_cache = {
        "search_feeds": SearchTool(),
        "list_feeds": feed_tool,
    }

    samples = asyncio.run(source.discover_samples("男生穿搭", 7))

    assert feed_tool.calls == 1
    assert len(samples) == 6
    assert samples[0]["note_id"].startswith("feed-note-")
    assert all(sample["retrieval_mode"] == "feed_fallback" for sample in samples)


def test_publish_uses_downloaded_images_and_official_tool(
    monkeypatch,
) -> None:
    class PublishTool:
        def __init__(self) -> None:
            self.payload = None

        async def ainvoke(self, payload: dict) -> dict:
            self.payload = payload
            return {"message": "发布成功", "feed_id": "new-note"}

    publish_tool = PublishTool()
    source = MCPContentSource("http://127.0.0.1:18060/mcp")
    source._tool_cache = {"publish_content": publish_tool}

    async def fake_download(run_id: str, images: list[str]) -> list[str]:
        assert run_id == "run-123"
        assert images == ["https://example.com/image.jpg"]
        return ["/app/images/run-123-01.jpg"]

    monkeypatch.setattr(source, "_download_publish_images", fake_download)
    result = asyncio.run(
        source.publish_image_text(
            run_id="run-123",
            title="测试标题",
            content="测试正文",
            topics=["测试话题"],
            images=["https://example.com/image.jpg"],
            visibility="公开可见",
            is_original=False,
        )
    )

    assert result["feed_id"] == "new-note"
    assert publish_tool.payload == {
        "title": "测试标题",
        "content": "测试正文",
        "images": ["/app/images/run-123-01.jpg"],
        "tags": ["测试话题"],
        "visibility": "公开可见",
        "is_original": False,
    }
