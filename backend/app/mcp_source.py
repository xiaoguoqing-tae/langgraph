from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

from .config import Settings
from .models import Note, TrendType


class ContentSource(Protocol):
    name: str

    async def check_login(self) -> dict[str, Any]: ...

    async def get_login_qrcode(self) -> dict[str, Any]: ...

    async def discover_samples(self, niche: str, window_days: int) -> list[dict[str, Any]]: ...

    async def search_notes(
        self,
        type_name: str,
        keywords: list[str],
        window_days: int,
        sample_note_ids: list[str] | None = None,
    ) -> list[Note]: ...

    async def hydrate_notes(self, notes: list[Note], keywords: list[str]) -> list[Note]: ...

    async def publish_image_text(
        self,
        run_id: str,
        title: str,
        content: str,
        topics: list[str],
        images: list[str],
        visibility: str,
        is_original: bool,
    ) -> dict[str, Any]: ...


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

    def __init__(
        self,
        mcp_url: str,
        publish_image_dir: str | Path | None = None,
        container_image_dir: str = "/app/images",
    ) -> None:
        self.mcp_url = mcp_url.rstrip("/")
        self.http_base_url = self.mcp_url.removesuffix("/mcp")
        self.publish_image_dir = Path(publish_image_dir or "integrations/xiaohongshu-mcp/images")
        self.container_image_dir = container_image_dir.rstrip("/")
        self._tool_cache: dict[str, Any] | None = None
        self._recent_cards: dict[str, dict[str, Any]] = {}
        self._recent_batches: dict[str, list[str]] = {}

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
        def secure_url(url: Any) -> str:
            text = str(url or "")
            if text.startswith("http://") and "xhscdn.com/" in text:
                return f"https://{text.removeprefix('http://')}"
            return text

        if isinstance(value, str):
            return secure_url(value)
        if not isinstance(value, dict):
            return ""
        for key in ("urlDefault", "url", "urlPre"):
            if value.get(key):
                return secure_url(value[key])
        for item in value.get("infoList") or []:
            if isinstance(item, dict) and item.get("url"):
                return secure_url(item["url"])
        return ""

    @classmethod
    def _normalize_search_item(cls, item: dict[str, Any]) -> dict[str, Any] | None:
        card = item.get("noteCard") or item.get("note_card") or item
        if not isinstance(card, dict):
            return None
        note_id = str(item.get("id") or item.get("note_id") or card.get("noteId") or "").strip()
        title = str(card.get("displayTitle") or card.get("title") or item.get("title") or "").strip()
        if not note_id:
            return None
        user = card.get("user") if isinstance(card.get("user"), dict) else {}
        interact = card.get("interactInfo") if isinstance(card.get("interactInfo"), dict) else {}
        likes = cls._parse_count(interact.get("likedCount") or item.get("likes"))
        collects = cls._parse_count(interact.get("collectedCount") or item.get("collects"))
        comments = cls._parse_count(interact.get("commentCount") or item.get("comments"))
        token = str(item.get("xsecToken") or item.get("xsec_token") or "")
        query = urlencode({"xsec_token": token, "xsec_source": "pc_search"}) if token else ""
        cover_url = cls._cover_url(card.get("cover") or item.get("cover"))
        return {
            "note_id": note_id,
            "url": f"https://www.xiaohongshu.com/explore/{note_id}" + (f"?{query}" if query else ""),
            "title": title,
            "cover_url": cover_url,
            "image_urls": [cover_url] if cover_url else [],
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

    async def _search_cards(
        self,
        query: str,
        window_days: int,
        allow_feed_fallback: bool = False,
    ) -> list[dict[str, Any]]:
        tools = await self._tools()
        search_tool = self._find_tool(tools, ["search_feeds", "search_notes", "search"])
        # Xiaohongshu A/B tests the filter panel labels. Passing filters makes the
        # MCP browser automation fail when a group such as "笔记类型" is absent.
        # Keep retrieval real and stable by using the tool's keyword-only path.
        retrieval_mode = "keyword_search"
        try:
            raw = self._as_data(await search_tool.ainvoke({"keyword": query}))
        except Exception:
            if not allow_feed_fallback:
                raise
            feed_tool = self._find_tool(tools, ["list_feeds", "feeds"])
            raw = self._as_data(await feed_tool.ainvoke({}))
            retrieval_mode = "feed_fallback"
        items = self._extract_items(raw)
        if not items and allow_feed_fallback:
            feed_tool = self._find_tool(tools, ["list_feeds", "feeds"])
            raw = self._as_data(await feed_tool.ainvoke({}))
            items = self._extract_items(raw)
            retrieval_mode = "feed_fallback"
        cards = []
        seen = set()
        for item in items:
            card = self._normalize_search_item(item)
            if card and card["note_id"] not in seen:
                card["retrieval_mode"] = retrieval_mode
                cards.append(card)
                seen.add(card["note_id"])
        ranked = self._score_cards(cards)
        batch_ids = [card["note_id"] for card in ranked]
        for card in ranked:
            note_id = card["note_id"]
            self._recent_cards[note_id] = dict(card)
            self._recent_batches[note_id] = batch_ids
        return [dict(card) for card in ranked]

    async def check_login(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=45) as client:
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

    async def discover_samples(self, niche: str, window_days: int) -> list[dict[str, Any]]:
        cards = await self._search_cards(niche, window_days, allow_feed_fallback=True)
        samples = []
        detail_tool = None
        for card in cards[:8]:
            hydrated = dict(card)
            if not hydrated["title"]:
                if detail_tool is None:
                    tools = await self._tools()
                    detail_tool = self._find_tool(
                        tools, ["get_feed_detail", "feed_detail", "detail"]
                    )
                hydrated = await self._hydrate_card(hydrated, [niche], detail_tool)
                self._recent_cards[hydrated["note_id"]] = dict(hydrated)
            if hydrated["title"]:
                sample = dict(hydrated)
                sample.pop("_xsec_token", None)
                sample.pop("_raw_engagement", None)
                samples.append(sample)
            if len(samples) >= 6:
                break
        if len(samples) < 3:
            raise RuntimeError(
                f"真实搜索返回 {len(cards)} 条记录，但仅 {len(samples)} 条详情可用，暂时无法分析爆款类型"
            )
        return samples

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
            image_urls = list(
                dict.fromkeys(
                    url
                    for image in images
                    if (url := self._cover_url(image))
                )
            )
            cover_url = self._cover_url(first_image) or card["cover_url"]
            card.update(
                {
                    "title": str(note.get("title") or card["title"]),
                    "text": str(note.get("desc") or ""),
                    "published_at": self._published_at(note.get("time")),
                    "author_name": str(user.get("nickname") or user.get("nickName") or card["author_name"]),
                    "cover_url": cover_url,
                    "image_urls": image_urls or ([cover_url] if cover_url else []),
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
        sample_note_ids: list[str] | None = None,
    ) -> list[Note]:
        candidates: dict[str, dict[str, Any]] = {}
        sample_note_ids = list(dict.fromkeys(sample_note_ids or []))
        if sample_note_ids:
            batch_ids: list[str] = []
            for note_id in sample_note_ids:
                batch_ids.extend(self._recent_batches.get(note_id, []))
            candidate_ids = list(dict.fromkeys([*sample_note_ids, *batch_ids]))
            for note_id in candidate_ids:
                card = self._recent_cards.get(note_id)
                if card:
                    candidates[note_id] = dict(card)

        if not candidates:
            query_parts = [type_name, *keywords[:2]]
            query = " ".join(dict.fromkeys(part.strip() for part in query_parts if part.strip()))
            for card in await self._search_cards(query, window_days):
                candidates[card["note_id"]] = card
        if not candidates:
            raise RuntimeError("xiaohongshu-mcp 未返回匹配的真实笔记")

        sample_order = {note_id: index for index, note_id in enumerate(sample_note_ids)}
        specific_terms = [term.strip().lower() for term in keywords[1:] if term.strip()]

        def relevance(card: dict[str, Any]) -> tuple[int, list[str]]:
            text = f"{card.get('title', '')} {card.get('text', '')}".lower()
            matched = []
            for term in specific_terms:
                pattern = re.escape(term).replace("x", ".+")
                if re.search(pattern, text, flags=re.IGNORECASE):
                    matched.append(term)
            return len(matched), matched

        ranked = self._score_cards(list(candidates.values()))
        ranked.sort(
            key=lambda card: (
                card["note_id"] in sample_order,
                -sample_order.get(card["note_id"], len(sample_order)),
                relevance(card)[0],
                card["viral_score"],
            ),
            reverse=True,
        )
        if sample_note_ids:
            ranked = [
                card
                for card in ranked
                if card["note_id"] in sample_order or relevance(card)[0] > 0
            ]
        ranked = [card for card in ranked if card["title"]][:8]
        if not ranked:
            raise RuntimeError("真实搜索结果存在，但暂时没有可展示的笔记标题")
        for card in ranked:
            card["tags"] = keywords[:4]
            _, matched_terms = relevance(card)
            prefix = (
                "模型归类样本"
                if card["note_id"] in sample_order
                else f"命中关键词：{'、'.join(matched_terms)}"
            )
            card["match_reason"] = (
                f"{prefix}；收藏 {card['collects']}、点赞 {card['likes']}、评论 {card['comments']}"
            )
            card.pop("_xsec_token", None)
            card.pop("_raw_engagement", None)
            card.pop("retrieval_mode", None)
        return ranked  # type: ignore[return-value]

    async def hydrate_notes(self, notes: list[Note], keywords: list[str]) -> list[Note]:
        tools = await self._tools()
        detail_tool = self._find_tool(tools, ["get_feed_detail", "feed_detail", "detail"])
        hydrated_notes = []
        for note in notes:
            cached = self._recent_cards.get(note["note_id"])
            card = {**(cached or {}), **note}
            hydrated = await self._hydrate_card(card, keywords, detail_tool)
            self._recent_cards[hydrated["note_id"]] = dict(hydrated)
            hydrated.pop("_xsec_token", None)
            hydrated.pop("_raw_engagement", None)
            hydrated.pop("retrieval_mode", None)
            hydrated_notes.append(hydrated)
        return hydrated_notes  # type: ignore[return-value]

    async def _download_publish_images(self, run_id: str, images: list[str]) -> list[str]:
        safe_run_id = re.sub(r"[^a-zA-Z0-9_-]", "", run_id)[:64]
        if not safe_run_id:
            raise ValueError("发布任务 ID 无效")
        self.publish_image_dir.mkdir(parents=True, exist_ok=True)
        content_type_suffixes = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "image/gif": ".gif",
        }
        container_paths = []
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.xiaohongshu.com/",
        }
        async with httpx.AsyncClient(timeout=60, follow_redirects=True, headers=headers) as client:
            for index, image_url in enumerate(images, start=1):
                response = await client.get(image_url)
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
                if content_type not in content_type_suffixes:
                    raise ValueError(f"第 {index} 张图片返回了无效类型: {content_type or '未知'}")
                if len(response.content) > 20 * 1024 * 1024:
                    raise ValueError(f"第 {index} 张图片超过 20MB")
                digest = hashlib.sha256(image_url.encode("utf-8")).hexdigest()[:10]
                filename = f"{safe_run_id}-{index:02d}-{digest}{content_type_suffixes[content_type]}"
                destination = self.publish_image_dir / filename
                destination.write_bytes(response.content)
                container_paths.append(str(PurePosixPath(self.container_image_dir) / filename))
        return container_paths

    async def publish_image_text(
        self,
        run_id: str,
        title: str,
        content: str,
        topics: list[str],
        images: list[str],
        visibility: str,
        is_original: bool,
    ) -> dict[str, Any]:
        local_images = await self._download_publish_images(run_id, images)
        tools = await self._tools()
        publish_tool = self._find_tool(tools, ["publish_content"])
        result = self._as_data(
            await publish_tool.ainvoke(
                {
                    "title": title,
                    "content": content,
                    "images": local_images,
                    "tags": topics,
                    "visibility": visibility,
                    "is_original": is_original,
                }
            )
        )
        return result if isinstance(result, dict) else {"result": result}


def create_source(settings: Settings) -> ContentSource:
    if settings.source_mode != "mcp":
        raise RuntimeError("Only XHS_SOURCE_MODE=mcp is supported")
    return MCPContentSource(
        settings.mcp_url,
        settings.publish_image_dir,
        settings.mcp_container_image_dir,
    )
