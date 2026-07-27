from __future__ import annotations

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field, field_validator


class AccountProfile(BaseModel):
    account_name: str = Field(default="通勤灵感簿", min_length=2, max_length=40)
    niche: str = Field(default="职场穿搭", min_length=2, max_length=40)
    target_audience: str = Field(default="22-30 岁初入职场女性", max_length=120)
    persona: str = Field(default="理性温柔的通勤搭配博主", max_length=120)
    tone: str = Field(default="真诚、具体、有生活感", max_length=120)
    knowledge: str = Field(default="基础款穿搭、通勤场景、低成本复用", max_length=1000)
    forbidden_claims: str = Field(default="不编造亲测体验，不使用绝对化功效", max_length=500)
    trend_window_days: Literal[7, 14, 30] = 7


class CreateRunRequest(BaseModel):
    profile: AccountProfile


class TypeSelection(BaseModel):
    mode: Literal["recommended", "custom"]
    type_id: str | None = None
    custom_text: str | None = Field(default=None, max_length=240)

    @field_validator("custom_text")
    @classmethod
    def strip_custom_text(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    def validate_choice(self) -> None:
        if self.mode == "recommended" and not self.type_id:
            raise ValueError("Recommended mode requires type_id")
        if self.mode == "custom" and not self.custom_text:
            raise ValueError("Custom mode requires custom_text")


class NoteSelection(BaseModel):
    note_ids: list[str] = Field(min_length=1, max_length=4)

    @field_validator("note_ids")
    @classmethod
    def unique_note_ids(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("note_ids must be unique")
        return value


class TrendType(TypedDict):
    type_id: str
    source: str
    name: str
    description: str
    audience_need: str
    keywords: list[str]
    hook_patterns: list[str]
    structure_patterns: list[str]
    trend_score: int
    growth: int
    sample_count: int


class Note(TypedDict):
    note_id: str
    url: str
    title: str
    cover_url: str
    author_name: str
    published_at: str
    likes: int
    collects: int
    comments: int
    viral_score: int
    match_reason: str
    tags: list[str]
    text: str


class WorkflowState(TypedDict, total=False):
    run_id: str
    profile: dict[str, Any]
    data_source: str
    trend_types: list[TrendType]
    selected_type: TrendType
    candidate_notes: list[Note]
    selected_note_ids: list[str]
    draft: dict[str, Any]
    review: dict[str, Any]
    retry_count: int
    errors: list[dict[str, str]]
