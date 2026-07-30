from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@dataclass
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
    llm_config_source: str = field(default="env", init=False)
    llm_key_source: str = field(default="env", init=False)
    _env_llm_base_url: str = field(default="", init=False, repr=False)
    _env_llm_model: str = field(default="", init=False, repr=False)
    _env_llm_api_key: str = field(default="", init=False, repr=False)

    def __post_init__(self) -> None:
        self._env_llm_base_url = self.llm_base_url
        self._env_llm_model = self.llm_model
        self._env_llm_api_key = self.llm_api_key
        self.llm_key_source = "env" if self.llm_api_key else "none"

    def configure_llm(
        self,
        *,
        model: str = "",
        base_url: str = "",
        api_key: str = "",
    ) -> None:
        custom_model = model.strip()
        custom_base_url = base_url.strip()
        custom_api_key = api_key.strip()
        self.llm_model = custom_model or self._env_llm_model
        self.llm_base_url = custom_base_url or self._env_llm_base_url
        self.llm_api_key = custom_api_key or self._env_llm_api_key
        self.llm_config_source = "custom" if custom_model or custom_base_url else "env"
        self.llm_key_source = "custom" if custom_api_key else ("env" if self._env_llm_api_key else "none")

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
