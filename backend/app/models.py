from __future__ import annotations

from typing import Any, Literal, TypedDict
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


PUBLISH_TITLE_MAX_LENGTH = 20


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


class LLMConfigRequest(BaseModel):
    model: str = Field(default="", max_length=120)
    base_url: str = Field(default="", max_length=500)
    api_key: str = Field(default="", max_length=500)

    @field_validator("model", "base_url", "api_key")
    @classmethod
    def strip_llm_config(cls, value: str) -> str:
        return value.strip()

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        if value and urlparse(value).scheme not in {"http", "https"}:
            raise ValueError("API Base URL must use HTTP or HTTPS")
        return value


class PublishRequest(BaseModel):
    confirmed: Literal[True]
    title: str = Field(min_length=1, max_length=PUBLISH_TITLE_MAX_LENGTH)
    content: str = Field(min_length=1, max_length=5000)
    topics: list[str] = Field(default_factory=list, max_length=10)
    images: list[str] = Field(min_length=1, max_length=9)
    visibility: Literal["公开可见", "仅自己可见", "仅互关好友可见"] = "公开可见"
    is_original: bool = False

    @field_validator("title", "content")
    @classmethod
    def strip_publish_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("topics")
    @classmethod
    def normalize_topics(cls, value: list[str]) -> list[str]:
        topics = [topic.strip().removeprefix("#").strip() for topic in value]
        topics = [topic for topic in topics if topic]
        return list(dict.fromkeys(topics))

    @field_validator("images")
    @classmethod
    def validate_image_urls(cls, value: list[str]) -> list[str]:
        images = list(dict.fromkeys(image.strip() for image in value if image.strip()))
        if not images:
            raise ValueError("至少需要一张发布图片")
        if any(urlparse(image).scheme not in {"http", "https"} for image in images):
            raise ValueError("发布图片必须是 HTTP 或 HTTPS 地址")
        return images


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
    publish_result: dict[str, Any]
    retry_count: int
    errors: list[dict[str, str]]
