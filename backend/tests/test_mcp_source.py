import asyncio

from app.mcp_source import MCPContentSource


def test_parse_xiaohongshu_counts() -> None:
    assert MCPContentSource._parse_count("1.7万") == 17_000
    assert MCPContentSource._parse_count("10万+") == 100_000
    assert MCPContentSource._parse_count("2,345") == 2_345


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
