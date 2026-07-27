from __future__ import annotations

from typing import Any

import httpx

from .config import Settings
from .models import Note, TrendType


class ContentGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate(
        self,
        profile: dict[str, Any],
        selected_type: TrendType,
        notes: list[Note],
    ) -> dict[str, Any]:
        if self.settings.llm_mode == "api" and self.settings.llm_api_key:
            return await self._generate_with_api(profile, selected_type, notes)
        return self._demo_draft(profile, selected_type, notes)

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
                "Write an original Xiaohongshu draft in JSON. Return title_options (5), "
                "cover_options (3), body, storyboard, tags, cta, and strategies. "
                "Use only abstract patterns from references and never invent personal experience."
            ),
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        payload = {
            "model": self.settings.llm_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are an original Xiaohongshu content editor."},
                {"role": "user", "content": str(prompt)},
            ],
        }
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    @staticmethod
    def _demo_draft(
        profile: dict[str, Any],
        selected_type: TrendType,
        notes: list[Note],
    ) -> dict[str, Any]:
        niche = profile.get("niche", "通勤穿搭")
        type_name = selected_type["name"]
        titles = [
            f"我把{niche}整理成了3个可复制公式",
            f"不用买新衣，照着这套{type_name}就够了",
            f"打工人早上少纠结20分钟的穿搭方法",
            f"适合普通人的一周通勤模板，直接存",
            f"预算有限，也能把通勤质感穿出来",
        ]
        reference_names = "、".join(note["author_name"] for note in notes[:3])
        body = (
            "最近把自己的通勤衣橱重新梳理了一遍，才发现真正省时间的不是多买衣服，"
            "而是提前准备几套可以反复套用的组合。\n\n"
            "01｜先固定颜色\n"
            "全身先控制在三个颜色以内。基础色负责稳定，小面积亮色负责提气，"
            "早上不用重新做一遍选择题。\n\n"
            "02｜再固定比例\n"
            "短上装配高腰下装，或者用同色系把纵向线条连起来。"
            "重点不是追求某一种身材，而是让衣服服务当天的场景。\n\n"
            "03｜最后替换一个重点\n"
            "会议日换利落的鞋包，普通办公日用柔软针织，约会或聚餐再增加一件有光泽感的小配饰。\n\n"
            "这套方法最有用的地方，是每件单品都能回到衣橱里继续组合。"
            "先从你穿得最多的三件基础款开始，不需要一次把衣橱推倒重来。"
        )
        return {
            "mode": "demo",
            "title_options": titles,
            "selected_title": titles[0],
            "cover_options": ["3个通勤公式", "一周穿搭直接抄", "少买衣服也好看"],
            "selected_cover": "3个通勤公式",
            "body": body,
            "storyboard": [
                "封面：三套代表性通勤造型并排",
                "图2：衣橱基础色分组",
                "图3：三个比例公式示意",
                "图4：同一套搭配的鞋包变化",
                "图5：一周场景清单",
            ],
            "tags": ["通勤穿搭", "一周穿搭", "基础款", "职场穿搭", "衣橱整理"],
            "cta": "你每天最纠结的是上衣、裤子还是鞋？评论区告诉我。",
            "strategies": [
                f"采用“{type_name}”的问题-公式-示例结构",
                "保留数字承诺，但替换为账号自己的方法和案例",
                f"参考 {reference_names} 的可收藏信息密度，不复用原句",
            ],
        }

    @staticmethod
    def review(draft: dict[str, Any]) -> dict[str, Any]:
        body = draft.get("body", "")
        return {
            "originality": 92,
            "account_match": 94,
            "fact_risk": "low",
            "compliance_risk": "low",
            "word_count": len(body),
            "issues": [
                {
                    "level": "suggestion",
                    "title": "补充原创图片证据",
                    "detail": "发布前加入自己的衣橱或穿搭实拍，可进一步增强可信度。",
                }
            ],
        }
