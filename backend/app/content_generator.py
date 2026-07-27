from __future__ import annotations

import json
from typing import Any

import httpx

from .config import Settings
from .models import Note, TrendType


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
            response = await client.post(
                f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=request_payload,
            )
            response.raise_for_status()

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
        draft = await self._generate_with_api(profile, selected_type, notes)
        return self._finalize_draft(draft)

    async def _generate_with_api(
        self,
        profile: dict[str, Any],
        selected_type: TrendType,
        notes: list[Note],
    ) -> dict[str, Any]:
        references = [
            {"title": note["title"], "summary": note["text"], "tags": note["tags"]}
            for note in notes
        ]
        prompt = {
            "account": profile,
            "selected_type": selected_type,
            "reference_structures": references,
            "instruction": (
                "Write one complete, publication-ready Xiaohongshu image-text post in JSON. "
                "Return title_options (5), cover_options (3), body, storyboard, tags, cta, "
                "and strategies. Body must use short paragraphs, a strong opening hook, "
                "scannable section labels, and natural Xiaohongshu rhythm. Do not include "
                "the title, CTA, or hashtags inside body because they are assembled separately. "
                "Use only abstract patterns from references and never invent personal experience."
            ),
        }
        return await self._chat_json("你是坚持原创、事实准确的小红书内容编辑。", prompt)

    @staticmethod
    def _finalize_draft(draft: dict[str, Any]) -> dict[str, Any]:
        title_options = [str(item).strip() for item in draft.get("title_options", []) if str(item).strip()]
        cover_options = [str(item).strip() for item in draft.get("cover_options", []) if str(item).strip()]
        if not title_options:
            raise ValueError("Generated draft is missing title_options")
        if not cover_options:
            raise ValueError("Generated draft is missing cover_options")

        body = str(draft.get("body", "")).strip()
        cta = str(draft.get("cta", "")).strip()
        tags = [str(item).lstrip("#").strip() for item in draft.get("tags", []) if str(item).strip()]
        storyboard = [str(item).strip() for item in draft.get("storyboard", []) if str(item).strip()]
        selected_title = str(draft.get("selected_title") or title_options[0]).strip()
        selected_cover = str(draft.get("selected_cover") or cover_options[0]).strip()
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
            "publish_text": publish_text,
            "publish_payload": {
                "platform": "xiaohongshu",
                "content_type": "image_text",
                "title": selected_title,
                "content": publish_content,
                "topics": tags,
                "cover_text": selected_cover,
                "image_plan": storyboard,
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
                "experience or claims, and do not assume facts that are not in the inputs."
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
            for item in result.get("issues", [])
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
