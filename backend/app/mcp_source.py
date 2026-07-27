from __future__ import annotations

import json
from typing import Any, Protocol

from .config import Settings
from .demo_data import notes_for_type, trend_types
from .models import Note, TrendType


class ContentSource(Protocol):
    name: str

    async def check_login(self) -> dict[str, Any]: ...

    async def discover_types(self, niche: str, window_days: int) -> list[TrendType]: ...

    async def search_notes(self, type_name: str, keywords: list[str]) -> list[Note]: ...


class DemoContentSource:
    name = "demo"

    async def check_login(self) -> dict[str, Any]:
        return {"connected": True, "account_name": "演示账号", "mode": "demo"}

    async def discover_types(self, niche: str, window_days: int) -> list[TrendType]:
        return trend_types()

    async def search_notes(self, type_name: str, keywords: list[str]) -> list[Note]:
        return notes_for_type(type_name)


class MCPContentSource:
    name = "xiaohongshu-mcp"

    def __init__(self, mcp_url: str) -> None:
        self.mcp_url = mcp_url

    async def _tools(self) -> dict[str, Any]:
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient
        except ImportError as exc:
            raise RuntimeError("langchain-mcp-adapters is not installed") from exc

        client = MultiServerMCPClient(
            {
                "xiaohongshu": {
                    "url": self.mcp_url,
                    "transport": "streamable_http",
                }
            }
        )
        tools = await client.get_tools()
        return {tool.name: tool for tool in tools}

    @staticmethod
    def _find_tool(tools: dict[str, Any], candidates: list[str]) -> Any:
        lowered = {name.lower(): tool for name, tool in tools.items()}
        for candidate in candidates:
            if candidate in lowered:
                return lowered[candidate]
        for name, tool in lowered.items():
            if any(candidate in name for candidate in candidates):
                return tool
        raise RuntimeError(f"MCP tool not found. Available tools: {', '.join(tools)}")

    @staticmethod
    def _as_data(value: Any) -> Any:
        if isinstance(value, (dict, list)):
            return value
        if hasattr(value, "content"):
            chunks = []
            for item in value.content:
                text = getattr(item, "text", None)
                if text:
                    chunks.append(text)
            value = "\n".join(chunks)
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return {"text": value}
        return value

    async def check_login(self) -> dict[str, Any]:
        tools = await self._tools()
        tool = self._find_tool(tools, ["check_login_status", "login_status"])
        result = self._as_data(await tool.ainvoke({}))
        return {"connected": True, "mode": self.name, "detail": result}

    async def discover_types(self, niche: str, window_days: int) -> list[TrendType]:
        # Type discovery requires aggregation and clustering. The first integration
        # uses real search availability while retaining deterministic sample scoring.
        await self.search_notes(niche, [niche])
        return trend_types()

    async def search_notes(self, type_name: str, keywords: list[str]) -> list[Note]:
        tools = await self._tools()
        search_tool = self._find_tool(tools, ["search_feeds", "search_notes", "search"])
        query = " ".join([type_name, *keywords[:3]])
        raw = self._as_data(await search_tool.ainvoke({"keyword": query}))
        items = raw if isinstance(raw, list) else raw.get("feeds", raw.get("items", []))
        if not items:
            raise RuntimeError("xiaohongshu-mcp returned no matching notes")

        normalized: list[Note] = []
        for index, item in enumerate(items[:8]):
            if not isinstance(item, dict):
                continue
            note_id = str(item.get("id") or item.get("note_id") or f"mcp-{index}")
            normalized.append(
                {
                    "note_id": note_id,
                    "url": item.get("url") or f"https://www.xiaohongshu.com/explore/{note_id}",
                    "title": item.get("title") or "未命名笔记",
                    "cover_url": item.get("cover") or item.get("cover_url") or "",
                    "author_name": item.get("author_name") or item.get("nickname") or "小红书作者",
                    "published_at": str(item.get("published_at") or "近期"),
                    "likes": int(item.get("likes") or item.get("liked_count") or 0),
                    "collects": int(item.get("collects") or item.get("collected_count") or 0),
                    "comments": int(item.get("comments") or item.get("comment_count") or 0),
                    "viral_score": max(70, 95 - index * 2),
                    "match_reason": f"真实搜索结果，与“{type_name}”关键词匹配",
                    "tags": keywords[:3],
                    "text": item.get("desc") or item.get("text") or "",
                }
            )
        return normalized


def create_source(settings: Settings) -> ContentSource:
    if settings.source_mode == "mcp":
        return MCPContentSource(settings.mcp_url)
    return DemoContentSource()
