from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .models import CreateRunRequest, NoteSelection, TypeSelection
from .workflow import get_run, resume_run, source, start_run


app = FastAPI(title="爆款工坊 API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "source_mode": source.name, "llm_mode": settings.llm_mode}


@app.get("/api/config/status")
async def config_status() -> dict:
    try:
        login = await source.check_login()
    except Exception as exc:
        login = {"connected": False, "mode": source.name, "detail": str(exc)}
    return {
        "source_mode": source.name,
        "mcp_url": settings.mcp_url,
        "login": login,
        "llm": {
            "mode": settings.llm_mode,
            "model": settings.llm_model,
            "configured": settings.llm_mode == "demo" or bool(settings.llm_api_key),
        },
    }


@app.post("/api/runs")
async def create_run(request: CreateRunRequest) -> dict:
    try:
        return await start_run(request.profile.model_dump())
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
