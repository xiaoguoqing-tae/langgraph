from __future__ import annotations

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field, field_validator


class AccountProfile(BaseModel):
    account_name: str = Field(min_length=2, max_length=40)
    niche: str = Field(min_length=2, max_length=40)
    target_audience: str = Field(default="", max_length=120)
    persona: str = Field(default="", max_length=120)
    tone: str = Field(default="", max_length=120)
    knowledge: str = Field(default="", max_length=1000)
    forbidden_claims: str = Field(default="", max_length=500)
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


class ReviewOptimizationRequest(BaseModel):
    issue_indexes: list[int] | None = Field(default=None, max_length=10)
    draft: dict[str, Any] | None = None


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
    growth: int | None
    sample_count: int
    sample_note_ids: list[str]


class Note(TypedDict):
    note_id: str
    url: str
    title: str
    cover_url: str
    image_urls: list[str]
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
