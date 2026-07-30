from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .models import CreateRunRequest, LLMConfigRequest, NoteSelection, PublishRequest, ReviewOptimizationRequest, TypeSelection
from .workflow import get_run, optimize_run, publish_run, resume_run, source, start_run


app = FastAPI(title="爆款工坊 API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def runtime_status() -> dict:
    issues = list(settings.configuration_issues)
    try:
        login = await source.check_login()
    except Exception as exc:
        login = {"connected": False, "mode": source.name, "detail": str(exc)}
    if not login.get("connected"):
        issues.append(str(login.get("detail") or "小红书 MCP 尚未登录"))
    return {
        "ready": not issues,
        "issues": issues,
        "source_mode": source.name,
        "mcp_url": settings.mcp_url,
        "login": login,
        "llm": {
            "mode": settings.llm_mode,
            "model": settings.llm_model,
            "base_url": settings.llm_base_url,
            "configured": bool(settings.llm_api_key) and settings.llm_mode == "api",
            "config_source": getattr(settings, "llm_config_source", "env"),
            "key_source": getattr(
                settings,
                "llm_key_source",
                "env" if settings.llm_api_key else "none",
            ),
        },
    }


@app.get("/api/health")
async def health() -> dict:
    issues = settings.configuration_issues
    return {
        "status": "ok" if not issues else "configuration_required",
        "ready": not issues,
        "source_mode": source.name,
        "llm_mode": settings.llm_mode,
        "issues": issues,
    }


@app.get("/api/config/status")
async def config_status() -> dict:
    return await runtime_status()


@app.put("/api/config/llm")
async def update_llm_config(request: LLMConfigRequest) -> dict:
    settings.configure_llm(
        model=request.model,
        base_url=request.base_url,
        api_key=request.api_key,
    )
    return await runtime_status()


@app.get("/api/config/login/qrcode")
async def login_qrcode() -> dict:
    try:
        return await source.get_login_qrcode()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"无法获取登录二维码: {exc}") from exc


@app.post("/api/runs")
async def create_run(request: CreateRunRequest) -> dict:
    try:
        status = await runtime_status()
        if not status["ready"]:
            raise HTTPException(status_code=503, detail="；".join(status["issues"]))
        return await start_run(request.profile.model_dump())
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/runs/{run_id}")
async def read_run(run_id: str) -> dict:
    try:
        return await get_run(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc


@app.post("/api/runs/{run_id}/type")
async def choose_type(run_id: str, selection: TypeSelection) -> dict:
    try:
        selection.validate_choice()
        return await resume_run(run_id, selection.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/runs/{run_id}/notes")
async def choose_notes(run_id: str, selection: NoteSelection) -> dict:
    try:
        return await resume_run(run_id, selection.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/runs/{run_id}/optimize")
async def optimize_review(run_id: str, request: ReviewOptimizationRequest) -> dict:
    try:
        return await optimize_run(run_id, request.issue_indexes, request.draft)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/runs/{run_id}/publish")
async def publish_content(run_id: str, request: PublishRequest) -> dict:
    try:
        return await publish_run(run_id, request.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"小红书发布失败: {exc}") from exc
