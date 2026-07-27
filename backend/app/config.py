from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    source_mode: str = os.getenv("XHS_SOURCE_MODE", "demo").lower()
    mcp_url: str = os.getenv("XHS_MCP_URL", "http://127.0.0.1:18060/mcp")
    llm_mode: str = os.getenv("LLM_MODE", "demo").lower()
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")


settings = Settings()
