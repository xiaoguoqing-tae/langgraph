from __future__ import annotations

import asyncio
import hashlib
import json
from typing import Any

import httpx

from .config import Settings
from .models import PUBLISH_TITLE_MAX_LENGTH, Note, TrendType


class ContentGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def _chat_json(self, system_prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self.settings.llm_mode != "api" or not self.settings.llm_api_key:
            raise RuntimeError("大模型未配置：请设置 LLM_API_KEY 和 LLM_MODE=api")

        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        request_payload = {
            "model": self.settings.llm_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
        }
        async with httpx.AsyncClient(timeout=90) as client:
            for attempt in range(2):
                try:
                    response = await client.post(
                        f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
                        headers=headers,
                        json=request_payload,
                    )
                    response.raise_for_status()
                    break
                except httpx.HTTPStatusError as exc:
                    retryable = exc.response.status_code == 429 or exc.response.status_code >= 500
                    if not retryable or attempt == 1:
                        raise RuntimeError(
                            f"大模型接口请求失败 ({exc.response.status_code})"
                        ) from exc
                except (httpx.TimeoutException, httpx.NetworkError) as exc:
                    if attempt == 1:
                        raise RuntimeError("大模型接口连接失败或响应超时") from exc
                await asyncio.sleep(1)

        content = response.json()["choices"][0]["message"]["content"]
        if isinstance(content, dict):
            return content
        cleaned = str(content).strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise RuntimeError("大模型没有返回有效 JSON") from exc

    async def generate(
        self,
        profile: dict[str, Any],
        selected_type: TrendType,
        notes: list[Note],
    ) -> dict[str, Any]:
        draft = self._unwrap_draft_payload(
            await self._generate_with_api(profile, selected_type, notes)
        )
        draft = self._attach_source_images(draft, notes)
        return self._finalize_draft(draft)

    async def optimize(
        self,
        profile: dict[str, Any],
        selected_type: TrendType,
        draft: dict[str, Any],
        issues: list[dict[str, Any]],
        notes: list[Note],
    ) -> dict[str, Any]:
        result = await self._chat_json(
            "你是严谨的小红书内容优化编辑，只修改审核意见指出的问题，并保持原创和账号人设。",
            {
                "account": profile,
                "selected_type": selected_type,
                "current_draft": draft,
                "review_issues": issues,
                "reference_notes": [
                    {"title": note["title"], "text": note["text"], "tags": note["tags"]}
                    for note in notes
                ],
                "instruction": (
                    "Apply every supplied review issue and return one complete, publication-ready "
                    "Xiaohongshu image-text post as JSON. Return title_options (5), cover_options (3), "
                    "selected_title, selected_cover, body, storyboard, tags, cta, and strategies. "
                    f"Every title in title_options and selected_title must be no more than "
                    f"{PUBLISH_TITLE_MAX_LENGTH} Unicode characters, including punctuation and emoji. "
                    "Preserve useful content and the user's edits outside the requested changes. Every "
                    "field must match the account profile and selected content type. Use reference notes "
                    "only for abstract structure and rhythm; do not copy wording, invent experience, or "
                    "add unsupported claims. Body must not repeat the title, CTA, or hashtags."
                ),
            },
        )
        result = self._unwrap_draft_payload(result)

        merged = {**draft, **result}
        if "title_options" in result and "selected_title" not in result:
            merged.pop("selected_title", None)
        if "cover_options" in result and "selected_cover" not in result:
            merged.pop("selected_cover", None)
        merged = self._attach_source_images(merged, notes)
        return self._finalize_draft(merged)

    async def discover_types(
        self,
        profile: dict[str, Any],
        samples: list[dict[str, Any]],
    ) -> list[TrendType]:
        sample_payload = [
            {
                "note_id": sample["note_id"],
                "title": sample["title"],
                "likes": sample["likes"],
                "collects": sample["collects"],
                "comments": sample["comments"],
                "viral_score": sample["viral_score"],
                "retrieval_mode": sample.get("retrieval_mode", "keyword_search"),
            }
            for sample in samples
        ]
        result = await self._chat_json(
            (
                "你是小红书账号内容策略师。真实样本只用于判断爆款结构和互动表现，"
                "最终类型必须严格符合账号赛道、目标人群、人设、语气和知识边界。"
            ),
            {
                "account": profile,
                "samples": sample_payload,
                "instruction": (
                    "归纳 3-6 个彼此不同、可由该账号持续创作的内容类型，并返回 JSON types 数组。"
                    "每个类型必须包含 name、description、audience_need、keywords、hook_patterns、"
                    "structure_patterns、sample_note_ids。name 和 description 必须明确属于 account.niche，"
                    "并符合 account.persona、account.tone、account.target_audience；不得输出与账号赛道无关的"
                    "样本主题。retrieval_mode=feed_fallback 表示样本来自通用推荐流，此时只能迁移钩子、节奏、"
                    "冲突、清单、教程等抽象结构，必须把主题完全改写到账号赛道。每个 sample_note_id 必须来自"
                    "samples。不得输出分数、增长率或虚构指标。"
                ),
            },
        )
        return self._finalize_trend_types(profile, samples, result)

    @staticmethod
    def _finalize_trend_types(
        profile: dict[str, Any],
        samples: list[dict[str, Any]],
        result: dict[str, Any],
    ) -> list[TrendType]:
        sample_lookup = {str(sample["note_id"]): sample for sample in samples}
        trend_types: list[TrendType] = []
        for item in (result.get("types") or [])[:6]:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            sample_ids = [
                str(note_id)
                for note_id in item.get("sample_note_ids") or []
                if str(note_id) in sample_lookup
            ]
            matched_samples = [sample_lookup[note_id] for note_id in dict.fromkeys(sample_ids)]
            if not name or not matched_samples:
                continue
            score = round(
                sum(int(sample["viral_score"]) for sample in matched_samples) / len(matched_samples)
            )
            fallback_adaptation = any(
                sample.get("retrieval_mode") == "feed_fallback" for sample in matched_samples
            )
            keywords = [
                str(keyword).strip()
                for keyword in item.get("keywords") or []
                if str(keyword).strip()
            ][:5]
            niche = str(profile["niche"]).strip()
            persona = str(profile.get("persona", "")).strip()
            audience = str(profile.get("target_audience", "")).strip()
            if niche not in name and fallback_adaptation:
                name = f"{niche}｜{name}"
            description = str(item.get("description", "")).strip()
            audience_need = str(item.get("audience_need", "")).strip()
            if fallback_adaptation:
                persona_text = f"，保持{persona}的人设" if persona else ""
                description = f"围绕{niche}{persona_text}，迁移真实爆款样本的内容结构。"
                audience_need = audience or audience_need
            keywords = list(dict.fromkeys([niche, *keywords]))[:5]
            trend_types.append(
                {
                    "type_id": hashlib.sha1(
                        f"{profile['niche']}:{name}".encode()
                    ).hexdigest()[:12],
                    "source": (
                        "xiaohongshu-mcp-feed+llm"
                        if fallback_adaptation
                        else "xiaohongshu-mcp+llm"
                    ),
                    "name": name[:40],
                    "description": description,
                    "audience_need": audience_need,
                    "keywords": keywords or [profile["niche"], name],
                    "hook_patterns": [
                        str(value).strip()
                        for value in item.get("hook_patterns") or []
                        if str(value).strip()
                    ][:4],
                    "structure_patterns": [
                        str(value).strip()
                        for value in item.get("structure_patterns") or []
                        if str(value).strip()
                    ][:4],
                    "trend_score": score,
                    "growth": None,
                    "sample_count": len(matched_samples),
                    "sample_note_ids": list(dict.fromkeys(sample_ids)),
                }
            )
        if len(trend_types) < 2:
            raise RuntimeError("大模型未能从真实样本中归纳出多个可靠类型")
        return sorted(
            trend_types,
            key=lambda item: (item["trend_score"], item["sample_count"]),
            reverse=True,
        )

    async def _generate_with_api(
        self,
        profile: dict[str, Any],
        selected_type: TrendType,
        notes: list[Note],
    ) -> dict[str, Any]:
        source_images = self._source_images(notes)
        references = [
            {
                "note_id": note["note_id"],
                "title": note["title"],
                "full_text": note["text"],
                "tags": note["tags"],
                "source_url": note["url"],
                "image_urls": note.get("image_urls") or [note["cover_url"]],
            }
            for note in notes
        ]
        prompt = {
            "account": profile,
            "selected_type": selected_type,
            "selected_reference_notes": references,
            "source_images_to_reuse": source_images,
            "instruction": (
                "Write one complete, publication-ready Xiaohongshu image-text post in JSON. Treat the first "
                "selected_reference_note as the primary imitation target, and closely adapt its title-hook "
                "formula, opening style, paragraph rhythm, section order, emotional progression, CTA pattern, "
                "and image-text pacing. Use the other selected notes to strengthen useful patterns. Do not merely "
                "summarize abstract strategies. Create a new topic-specific article for the supplied account, "
                "without copying sentences, unique anecdotes, data, or claims from the references. Return "
                "title_options (5), cover_options (3), body, storyboard, tags, cta, strategies, and visual_pages. "
                f"Every title in title_options must be no more than {PUBLISH_TITLE_MAX_LENGTH} Unicode "
                "characters, including punctuation and emoji. "
                "visual_pages must contain one item for every source_images_to_reuse item and preserve its "
                "image_key exactly; each item contains image_key, role, overlay_text, caption, and layout. The "
                "actual source images will be reused directly, so write overlay text and captions that match the "
                "new article and the page sequence. Body uses short paragraphs and must not repeat title, CTA, "
                "or hashtags. Every generated text must match the account profile and forbidden claims."
            ),
        }
        return await self._chat_json(
            "你是小红书爆款仿写编辑，忠实迁移勾选笔记的写作和图文编排方式，同时保证新文案原创。",
            prompt,
        )

    @staticmethod
    def _source_images(notes: list[Note], limit: int = 9) -> list[dict[str, Any]]:
        image_lists = []
        for note in notes:
            urls = list(dict.fromkeys(note.get("image_urls") or [note.get("cover_url", "")]))
            image_lists.append((note, [url for url in urls if url]))

        selected = []
        image_index = 0
        while len(selected) < limit:
            added = False
            for note, urls in image_lists:
                if image_index >= len(urls):
                    continue
                selected.append(
                    {
                        "image_key": f"{note['note_id']}:{image_index}",
                        "image_url": urls[image_index],
                        "source_note_id": note["note_id"],
                        "source_note_title": note["title"],
                        "source_url": note["url"],
                        "source_image_index": image_index,
                    }
                )
                added = True
                if len(selected) >= limit:
                    break
            if not added:
                break
            image_index += 1
        return selected

    @classmethod
    def _attach_source_images(
        cls,
        draft: dict[str, Any],
        notes: list[Note],
    ) -> dict[str, Any]:
        source_images = cls._source_images(notes)
        raw_pages = draft.get("visual_pages") if isinstance(draft.get("visual_pages"), list) else []
        page_lookup = {
            str(page.get("image_key")): page
            for page in raw_pages
            if isinstance(page, dict) and page.get("image_key")
        }
        visual_pages = []
        for index, source_image in enumerate(source_images):
            generated = page_lookup.get(source_image["image_key"], {})
            visual_pages.append(
                {
                    **source_image,
                    "role": cls._value_text(generated.get("role")) or ("封面" if index == 0 else "正文配图"),
                    "overlay_text": cls._value_text(generated.get("overlay_text"))
                    or (cls._value_text(draft.get("selected_cover")) if index == 0 else ""),
                    "caption": cls._value_text(generated.get("caption")),
                    "layout": cls._value_text(generated.get("layout")) or "保留原图比例",
                }
            )
        return {**draft, "visual_pages": visual_pages}

    @classmethod
    def _value_text(cls, value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        if isinstance(value, (int, float, bool)):
            return str(value)
        if isinstance(value, list):
            return "\n\n".join(
                text for item in value if (text := cls._value_text(item))
            )
        if isinstance(value, dict):
            return "\n\n".join(
                text for item in value.values() if (text := cls._value_text(item))
            )
        return str(value).strip()

    @staticmethod
    def _unwrap_draft_payload(result: dict[str, Any]) -> dict[str, Any]:
        for key in ("optimized_draft", "draft", "optimized_post", "post", "content"):
            nested = result.get(key)
            if isinstance(nested, dict):
                return nested
        return result

    @classmethod
    def _string_list(cls, value: Any, item_keys: tuple[str, ...]) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            if text.startswith("["):
                try:
                    return cls._string_list(json.loads(text), item_keys)
                except json.JSONDecodeError:
                    pass
            lines = [line.strip(" -•\t") for line in text.splitlines() if line.strip(" -•\t")]
            return lines or [text]
        if isinstance(value, dict):
            for container_key in ("items", "options", "list", "values"):
                if container_key in value:
                    return cls._string_list(value[container_key], item_keys)
            parts = [cls._value_text(value.get(key)) for key in item_keys if value.get(key)]
            text = "：".join(dict.fromkeys(part for part in parts if part))
            return [text] if text else cls._string_list(list(value.values()), item_keys)
        values = value if isinstance(value, list) else [value]
        result = []
        for item in values:
            if isinstance(item, dict):
                parts = [cls._value_text(item.get(key)) for key in item_keys if item.get(key)]
                text = "：".join(dict.fromkeys(part for part in parts if part))
            else:
                text = cls._value_text(item)
            if text and text not in result:
                result.append(text)
        return result

    @staticmethod
    def _limit_title(value: str) -> str:
        return value[:PUBLISH_TITLE_MAX_LENGTH].rstrip()

    @classmethod
    def _finalize_draft(cls, draft: dict[str, Any]) -> dict[str, Any]:
        raw_title_options = cls._string_list(
            draft.get("title_options")
            or draft.get("titles")
            or draft.get("title")
            or draft.get("selected_title"),
            ("title", "text", "value", "content"),
        )[:5]
        title_options = list(dict.fromkeys(
            limited
            for title in raw_title_options
            if (limited := cls._limit_title(title))
        ))[:5]
        cover_options = cls._string_list(
            draft.get("cover_options")
            or draft.get("covers")
            or draft.get("cover_text")
            or draft.get("selected_cover"),
            ("text", "title", "copy", "content"),
        )[:3]
        if not title_options:
            raise ValueError("Generated draft is missing title_options")
        if not cover_options:
            cover_options = title_options[:3]

        body = cls._value_text(draft.get("body"))
        if not body:
            raise ValueError("Generated draft is missing body")
        cta = cls._value_text(draft.get("cta"))
        tags = [
            item.lstrip("#").strip()
            for item in cls._string_list(draft.get("tags"), ("tag", "name", "topic", "text"))
            if item.lstrip("#").strip()
        ][:10]
        storyboard = cls._string_list(
            draft.get("storyboard"),
            ("scene", "shot", "visual", "copy", "description", "content", "text"),
        )[:12]
        strategies = cls._string_list(
            draft.get("strategies"),
            ("strategy", "title", "detail", "description", "content", "text"),
        )[:8]
        raw_selected_title = cls._value_text(draft.get("selected_title"))
        selected_title = cls._limit_title(raw_selected_title) if raw_selected_title else title_options[0]
        if selected_title not in title_options:
            title_options = [selected_title, *title_options][:5]
        selected_cover = cls._value_text(draft.get("selected_cover")) or cover_options[0]
        visual_pages = [
            {
                "image_key": cls._value_text(page.get("image_key")),
                "image_url": cls._value_text(page.get("image_url")),
                "source_note_id": cls._value_text(page.get("source_note_id")),
                "source_note_title": cls._value_text(page.get("source_note_title")),
                "source_url": cls._value_text(page.get("source_url")),
                "source_image_index": int(page.get("source_image_index", 0)),
                "role": cls._value_text(page.get("role")),
                "overlay_text": cls._value_text(page.get("overlay_text")),
                "caption": cls._value_text(page.get("caption")),
                "layout": cls._value_text(page.get("layout")),
            }
            for page in draft.get("visual_pages") or []
            if isinstance(page, dict) and cls._value_text(page.get("image_url"))
        ][:9]
        publish_content = "\n\n".join(part for part in [body, cta] if part)
        topic_line = " ".join(f"#{tag}" for tag in tags)
        publish_text = "\n\n".join(part for part in [selected_title, publish_content, topic_line] if part)

        return {
            **draft,
            "title_options": title_options,
            "cover_options": cover_options,
            "selected_title": selected_title,
            "selected_cover": selected_cover,
            "body": body,
            "cta": cta,
            "tags": tags,
            "storyboard": storyboard,
            "strategies": strategies,
            "visual_pages": visual_pages,
            "publish_text": publish_text,
            "publish_payload": {
                "platform": "xiaohongshu",
                "content_type": "image_text",
                "title": selected_title,
                "content": publish_content,
                "topics": tags,
                "cover_text": selected_cover,
                "image_plan": storyboard,
                "images": [page["image_url"] for page in visual_pages],
                "image_pages": visual_pages,
                "image_source": "selected_reference_notes",
                "status": "ready_for_review",
            },
        }

    async def review(
        self,
        profile: dict[str, Any],
        draft: dict[str, Any],
        notes: list[Note],
    ) -> dict[str, Any]:
        payload = {
            "account": profile,
            "draft": {
                "title": draft.get("selected_title"),
                "body": draft.get("body"),
                "cta": draft.get("cta"),
                "tags": draft.get("tags", []),
                "visual_pages": [
                    {
                        "source_note_title": page.get("source_note_title"),
                        "source_url": page.get("source_url"),
                        "source_image_index": page.get("source_image_index"),
                        "overlay_text": page.get("overlay_text"),
                    }
                    for page in draft.get("visual_pages", [])
                ],
            },
            "reference_notes": [
                {"title": note["title"], "text": note["text"]}
                for note in notes
            ],
            "instruction": (
                "Audit the draft and return JSON with originality (0-100), account_match "
                "(0-100), fact_risk (low|medium|high), compliance_risk (low|medium|high), "
                "and issues. Each issue must contain level (error|warning|suggestion), title, "
                "and detail. Compare against the supplied references, flag unsupported personal "
                "experience or claims, and do not assume facts that are not in the inputs. The images "
                "are reused directly from selected reference notes; add a warning when image reuse rights "
                "or attribution have not been confirmed."
            ),
        }
        result = await self._chat_json("你是严格的小红书原创与合规审核员。", payload)
        allowed_risks = {"low", "medium", "high"}
        issues = [
            {
                "level": str(item.get("level", "warning")),
                "title": str(item.get("title", "需要人工确认")),
                "detail": str(item.get("detail", "")),
            }
            for item in result.get("issues") or []
            if isinstance(item, dict)
        ]
        return {
            "originality": max(0, min(100, int(result.get("originality", 0)))),
            "account_match": max(0, min(100, int(result.get("account_match", 0)))),
            "fact_risk": result.get("fact_risk") if result.get("fact_risk") in allowed_risks else "high",
            "compliance_risk": result.get("compliance_risk") if result.get("compliance_risk") in allowed_risks else "high",
            "word_count": len(draft.get("body", "")),
            "issues": issues,
        }
