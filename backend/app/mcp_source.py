from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

from .config import Settings
from .models import Note, TrendType


class ContentSource(Protocol):
    name: str

    async def check_login(self) -> dict[str, Any]: ...

    async def get_login_qrcode(self) -> dict[str, Any]: ...

    async def discover_types(self, niche: str, window_days: int) -> list[TrendType]: ...

    async def search_notes(
        self,
        type_name: str,
        keywords: list[str],
        window_days: int,
    ) -> list[Note]: ...


class MCPContentSource:
    name = "xiaohongshu-mcp"

    TYPE_QUERIES = [
        ("教程方法", "教程", "提炼可执行步骤和方法，适合用户收藏复用。"),
        ("避坑清单", "避坑", "聚焦常见错误、风险和替代方案。"),
        ("场景方案", "场景", "围绕具体时间、地点或人群提供解决方案。"),
        ("对比测评", "对比", "通过差异和结果对比帮助用户做选择。"),
        ("新手入门", "新手", "降低第一次尝试的门槛和决策成本。"),
        ("清单合集", "清单", "用结构化清单提高信息密度和收藏价值。"),
    ]

    def __init__(self, mcp_url: str) -> None:
        self.mcp_url = mcp_url.rstrip("/")
        self.http_base_url = self.mcp_url.removesuffix("/mcp")
        self._tool_cache: dict[str, Any] | None = None

    async def _tools(self) -> dict[str, Any]:
        if self._tool_cache is not None:
            return self._tool_cache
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
        self._tool_cache = {tool.name: tool for tool in tools}
        return self._tool_cache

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

    @classmethod
    def _as_data(cls, value: Any) -> Any:
        content = getattr(value, "content", None)
        if content is not None:
            value = content
        if isinstance(value, list) and value and all(
            isinstance(item, dict) and item.get("type") in {"text", "image"}
            for item in value
        ):
            value = "\n".join(
                str(item.get("text", ""))
                for item in value
                if item.get("type") == "text" and item.get("text")
            )
        if isinstance(value, (dict, list)):
            return value
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return {"text": value}
        return value

    @classmethod
    def _extract_items(cls, value: Any) -> list[dict[str, Any]]:
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if not isinstance(value, dict):
            return []
        for key in ("feeds", "items", "list", "data", "result"):
            if key not in value:
                continue
            items = cls._extract_items(value[key])
            if items:
                return items
        return []

    @staticmethod
    def _parse_count(value: Any) -> int:
        if isinstance(value, (int, float)):
            return max(0, int(value))
        text = str(value or "0").strip().replace(",", "").replace("+", "")
        multiplier = 1
        if text.endswith("万"):
            multiplier, text = 10_000, text[:-1]
        elif text.endswith("亿"):
            multiplier, text = 100_000_000, text[:-1]
        elif text.endswith("千"):
            multiplier, text = 1_000, text[:-1]
        match = re.search(r"\d+(?:\.\d+)?", text)
        return int(float(match.group()) * multiplier) if match else 0

    @staticmethod
    def _cover_url(value: Any) -> str:
        if isinstance(value, str):
            return value
        if not isinstance(value, dict):
            return ""
        for key in ("urlDefault", "url", "urlPre"):
            if value.get(key):
                return str(value[key])
        for item in value.get("infoList", []):
            if isinstance(item, dict) and item.get("url"):
                return str(item["url"])
        return ""

    @classmethod
    def _normalize_search_item(cls, item: dict[str, Any]) -> dict[str, Any] | None:
        card = item.get("noteCard") or item.get("note_card") or item
        if not isinstance(card, dict):
            return None
        note_id = str(item.get("id") or item.get("note_id") or card.get("noteId") or "").strip()
        title = str(card.get("displayTitle") or card.get("title") or item.get("title") or "").strip()
        if not note_id or not title:
            return None
        user = card.get("user") if isinstance(card.get("user"), dict) else {}
        interact = card.get("interactInfo") if isinstance(card.get("interactInfo"), dict) else {}
        likes = cls._parse_count(interact.get("likedCount") or item.get("likes"))
        collects = cls._parse_count(interact.get("collectedCount") or item.get("collects"))
        comments = cls._parse_count(interact.get("commentCount") or item.get("comments"))
        token = str(item.get("xsecToken") or item.get("xsec_token") or "")
        query = urlencode({"xsec_token": token, "xsec_source": "pc_search"}) if token else ""
        return {
            "note_id": note_id,
            "url": f"https://www.xiaohongshu.com/explore/{note_id}" + (f"?{query}" if query else ""),
            "title": title,
            "cover_url": cls._cover_url(card.get("cover") or item.get("cover")),
            "author_name": str(user.get("nickname") or user.get("nickName") or item.get("nickname") or "小红书作者"),
            "published_at": "近期",
            "likes": likes,
            "collects": collects,
            "comments": comments,
            "viral_score": 0,
            "match_reason": "",
            "tags": [],
            "text": "",
            "_xsec_token": token,
            "_raw_engagement": likes + collects * 2 + comments * 3,
        }

    @classmethod
    def _score_cards(cls, cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not cards:
            return []
        logs = [math.log1p(max(0, int(card.get("_raw_engagement", 0)))) for card in cards]
        low, high = min(logs), max(logs)
        for card, value in zip(cards, logs, strict=True):
            ratio = (value - low) / (high - low) if high > low else 0.5
            card["viral_score"] = round(60 + ratio * 39)
        return sorted(cards, key=lambda item: (item["viral_score"], item["collects"], item["likes"]), reverse=True)

    @staticmethod
    def _publish_filter(window_days: int) -> str:
        return "一周内" if window_days <= 7 else "半年内"

    async def _search_cards(self, query: str, window_days: int) -> list[dict[str, Any]]:
        tools = await self._tools()
        search_tool = self._find_tool(tools, ["search_feeds", "search_notes", "search"])
        raw = self._as_data(
            await search_tool.ainvoke(
                {
                    "keyword": query,
                    "filters": {
                        "sort_by": "综合",
                        "note_type": "图文",
                        "publish_time": self._publish_filter(window_days),
                    },
                }
            )
        )
        items = self._extract_items(raw)
        cards = []
        seen = set()
        for item in items:
            card = self._normalize_search_item(item)
            if card and card["note_id"] not in seen:
                cards.append(card)
                seen.add(card["note_id"])
        return self._score_cards(cards)

    async def check_login(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(f"{self.http_base_url}/api/v1/login/status")
                response.raise_for_status()
            payload = response.json()
            data = payload.get("data", payload)
            connected = bool(data.get("is_logged_in"))
            return {
                "connected": connected,
                "mode": self.name,
                "account_name": data.get("username"),
                "detail": payload.get("message") or ("已登录" if connected else "未登录"),
            }
        except Exception as exc:
            return {"connected": False, "mode": self.name, "detail": f"MCP 服务不可用: {exc}"}

    async def get_login_qrcode(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.get(f"{self.http_base_url}/api/v1/login/qrcode")
            response.raise_for_status()
        payload = response.json()
        if payload.get("error"):
            raise RuntimeError(str(payload["error"]))
        return payload.get("data", payload)

    async def discover_types(self, niche: str, window_days: int) -> list[TrendType]:
        discovered: list[TrendType] = []
        for label, term, description in self.TYPE_QUERIES:
            cards = await self._search_cards(f"{niche} {term}", window_days)
            if not cards:
                continue
            top_cards = cards[:5]
            score = round(sum(card["viral_score"] for card in top_cards) / len(top_cards))
            type_id = hashlib.sha1(f"{niche}:{term}".encode()).hexdigest()[:12]
            discovered.append(
                {
                    "type_id": type_id,
                    "source": "xiaohongshu-mcp",
                    "name": f"{niche}{label}",
                    "description": description,
                    "audience_need": f"希望快速获得{niche}可执行建议的用户",
                    "keywords": [niche, term],
                    "hook_patterns": [card["title"] for card in top_cards[:3]],
                    "structure_patterns": ["创作时由模型从真实样本正文中提取"],
                    "trend_score": score,
                    "growth": None,
                    "sample_count": len(cards),
                }
            )
        if len(discovered) < 2:
            raise RuntimeError("真实搜索样本不足，无法形成多个可靠爆款类型")
        return sorted(
            discovered,
            key=lambda item: (item["trend_score"], item["sample_count"]),
            reverse=True,
        )[:6]

    @classmethod
    def _published_at(cls, value: Any) -> str:
        try:
            timestamp = int(value)
        except (TypeError, ValueError):
            return "近期"
        if timestamp > 10_000_000_000:
            timestamp //= 1000
        try:
            return datetime.fromtimestamp(timestamp, tz=timezone.utc).date().isoformat()
        except (OverflowError, OSError, ValueError):
            return "近期"

    async def _hydrate_card(
        self,
        card: dict[str, Any],
        keywords: list[str],
        detail_tool: Any,
    ) -> dict[str, Any]:
        token = card.get("_xsec_token", "")
        if not token:
            return card
        try:
            raw = self._as_data(
                await detail_tool.ainvoke(
                    {
                        "feed_id": card["note_id"],
                        "xsec_token": token,
                        "load_all_comments": False,
                    }
                )
            )
            data = raw.get("data", raw) if isinstance(raw, dict) else {}
            note = data.get("note", data) if isinstance(data, dict) else {}
            if not isinstance(note, dict):
                return card
            interact = note.get("interactInfo") if isinstance(note.get("interactInfo"), dict) else {}
            user = note.get("user") if isinstance(note.get("user"), dict) else {}
            images = note.get("imageList") if isinstance(note.get("imageList"), list) else []
            first_image = images[0] if images and isinstance(images[0], dict) else {}
            card.update(
                {
                    "title": str(note.get("title") or card["title"]),
                    "text": str(note.get("desc") or ""),
                    "published_at": self._published_at(note.get("time")),
                    "author_name": str(user.get("nickname") or user.get("nickName") or card["author_name"]),
                    "cover_url": self._cover_url(first_image) or card["cover_url"],
                    "likes": self._parse_count(interact.get("likedCount") or card["likes"]),
                    "collects": self._parse_count(interact.get("collectedCount") or card["collects"]),
                    "comments": self._parse_count(interact.get("commentCount") or card["comments"]),
                }
            )
        except Exception:
            pass
        card["tags"] = keywords[:4]
        card["_raw_engagement"] = card["likes"] + card["collects"] * 2 + card["comments"] * 3
        return card

    async def search_notes(
        self,
        type_name: str,
        keywords: list[str],
        window_days: int,
    ) -> list[Note]:
        queries = [type_name, *[f"{type_name} {keyword}" for keyword in keywords[:2]]]
        candidates: dict[str, dict[str, Any]] = {}
        for query in queries:
            for card in await self._search_cards(query, window_days):
                candidates.setdefault(card["note_id"], card)
            if len(candidates) >= 12:
                break
        if not candidates:
            raise RuntimeError("xiaohongshu-mcp 未返回匹配的真实笔记")

        tools = await self._tools()
        detail_tool = self._find_tool(tools, ["get_feed_detail", "feed_detail", "detail"])
        ranked = self._score_cards(list(candidates.values()))[:12]
        hydrated = []
        for card in ranked:
            hydrated.append(await self._hydrate_card(card, keywords, detail_tool))
            if len(hydrated) >= 8:
                break
        ranked = self._score_cards(hydrated)[:8]
        for card in ranked:
            card["match_reason"] = (
                f"真实搜索结果：收藏 {card['collects']}、点赞 {card['likes']}、评论 {card['comments']}"
            )
            card.pop("_xsec_token", None)
            card.pop("_raw_engagement", None)
        return ranked  # type: ignore[return-value]


def create_source(settings: Settings) -> ContentSource:
    if settings.source_mode != "mcp":
        raise RuntimeError("Only XHS_SOURCE_MODE=mcp is supported")
    return MCPContentSource(settings.mcp_url)
