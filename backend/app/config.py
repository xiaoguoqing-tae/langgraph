from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@dataclass(frozen=True)
class Settings:
    source_mode: str = os.getenv("XHS_SOURCE_MODE", "mcp").lower()
    mcp_url: str = os.getenv("XHS_MCP_URL", "http://127.0.0.1:18060/mcp")
    publish_image_dir: str = os.getenv(
        "XHS_PUBLISH_IMAGE_DIR",
        str(Path(__file__).resolve().parents[2] / "integrations" / "xiaohongshu-mcp" / "images"),
    )
    mcp_container_image_dir: str = os.getenv(
        "XHS_MCP_CONTAINER_IMAGE_DIR", "/app/images"
    )
    llm_mode: str = os.getenv("LLM_MODE", "api").lower()
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    llm_api_key: str = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY", "")

    @property
    def configuration_issues(self) -> list[str]:
        issues = []
        if self.source_mode != "mcp":
            issues.append("XHS_SOURCE_MODE 必须设置为 mcp")
        if self.llm_mode != "api":
            issues.append("LLM_MODE 必须设置为 api")
        if not self.llm_api_key:
            issues.append("缺少 LLM_API_KEY 或 OPENAI_API_KEY")
        if not self.llm_base_url:
            issues.append("缺少 LLM_BASE_URL")
        if not self.llm_model:
            issues.append("缺少 LLM_MODEL")
        return issues


settings = Settings()
