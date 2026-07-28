from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .config import settings
from .content_generator import ContentGenerator
from .mcp_source import create_source
from .models import TrendType, WorkflowState


source = create_source(settings)
generator = ContentGenerator(settings)


async def discover_types(state: WorkflowState) -> dict:
    profile = state["profile"]
    samples = await source.discover_samples(profile["niche"], profile["trend_window_days"])
    types = await generator.discover_types(profile, samples)
    return {"trend_types": types, "data_source": source.name}


def select_type(state: WorkflowState) -> dict:
    selection = interrupt(
        {
            "kind": "select_type",
            "trend_types": state["trend_types"],
            "data_source": state["data_source"],
        }
    )
    if selection["mode"] == "custom":
        custom_text = selection["custom_text"].strip()
        selected: TrendType = {
            "type_id": f"custom-{uuid4().hex[:8]}",
            "source": "custom",
            "name": custom_text[:28],
            "description": "用户自定义搜索意图，将通过真实搜索结果验证。",
            "audience_need": state["profile"]["target_audience"],
            "keywords": [part for part in custom_text.replace("，", " ").split() if part][:5]
            or [custom_text],
            "hook_patterns": ["根据搜索结果提取"],
            "structure_patterns": ["根据搜索结果提取"],
            "trend_score": 0,
            "growth": 0,
            "sample_count": 0,
            "sample_note_ids": [],
        }
        return {"selected_type": selected}

    selected = next(
        item for item in state["trend_types"] if item["type_id"] == selection["type_id"]
    )
    return {"selected_type": selected}


async def search_type_notes(state: WorkflowState) -> dict:
    selected_type = state["selected_type"]
    sample_note_ids = (
        []
        if selected_type["source"] == "xiaohongshu-mcp-feed+llm"
        else selected_type["sample_note_ids"]
    )
    notes = await source.search_notes(
        selected_type["name"],
        selected_type["keywords"],
        state["profile"]["trend_window_days"],
        sample_note_ids,
    )
    if selected_type["source"] == "custom":
        selected_type = {
            **selected_type,
            "sample_count": len(notes),
            "trend_score": round(sum(note["viral_score"] for note in notes) / len(notes)),
        }
    return {"candidate_notes": notes[:8], "selected_type": selected_type}


def select_notes(state: WorkflowState) -> dict:
    selection = interrupt(
        {
            "kind": "select_notes",
            "notes": state["candidate_notes"],
            "selected_type": state["selected_type"],
        }
    )
    valid_ids = {note["note_id"] for note in state["candidate_notes"]}
    selected_ids = [note_id for note_id in selection["note_ids"] if note_id in valid_ids]
    if not 1 <= len(selected_ids) <= 4:
        raise ValueError("Select between 1 and 4 valid notes")
    return {"selected_note_ids": selected_ids}


async def generate_content(state: WorkflowState) -> dict:
    note_lookup = {note["note_id"]: note for note in state["candidate_notes"]}
    notes = [note_lookup[note_id] for note_id in state["selected_note_ids"]]
    notes = await source.hydrate_notes(notes, state["selected_type"]["keywords"])
    hydrated_lookup = {note["note_id"]: note for note in notes}
    candidate_notes = [
        hydrated_lookup.get(note["note_id"], note) for note in state["candidate_notes"]
    ]
    draft = await generator.generate(state["profile"], state["selected_type"], notes)
    return {"draft": draft, "candidate_notes": candidate_notes}


async def review_content(state: WorkflowState) -> dict:
    notes = [
        note for note in state["candidate_notes"] if note["note_id"] in state["selected_note_ids"]
    ]
    review = await generator.review(state["profile"], state["draft"], notes)
    return {"review": review}


builder = StateGraph(WorkflowState)
builder.add_node("discover_types", discover_types)
builder.add_node("select_type", select_type)
builder.add_node("search_type_notes", search_type_notes)
builder.add_node("select_notes", select_notes)
builder.add_node("generate_content", generate_content)
builder.add_node("review_content", review_content)
builder.add_edge(START, "discover_types")
builder.add_edge("discover_types", "select_type")
builder.add_edge("select_type", "search_type_notes")
builder.add_edge("search_type_notes", "select_notes")
builder.add_edge("select_notes", "generate_content")
builder.add_edge("generate_content", "review_content")
builder.add_edge("review_content", END)
graph = builder.compile(checkpointer=InMemorySaver())


def graph_config(run_id: str) -> dict:
    return {"configurable": {"thread_id": run_id}}


def snapshot_payload(snapshot) -> dict:
    values = snapshot.values or {}
    interrupts = []
    for task in snapshot.tasks:
        interrupts.extend(item.value for item in task.interrupts)

    if interrupts:
        stage = interrupts[0].get("kind", "running")
    elif values.get("review"):
        stage = "completed"
    elif snapshot.next:
        stage = snapshot.next[0]
    else:
        stage = "completed"

    return {
        "run_id": values.get("run_id"),
        "stage": stage,
        "pending": list(snapshot.next),
        "interrupts": interrupts,
        "data_source": values.get("data_source", source.name),
        "profile": values.get("profile"),
        "trend_types": values.get("trend_types", []),
        "selected_type": values.get("selected_type"),
        "candidate_notes": values.get("candidate_notes", []),
        "selected_note_ids": values.get("selected_note_ids", []),
        "draft": values.get("draft"),
        "review": values.get("review"),
        "publish_result": values.get("publish_result"),
    }


async def start_run(profile: dict) -> dict:
    run_id = uuid4().hex
    config = graph_config(run_id)
    await graph.ainvoke(
        {
            "run_id": run_id,
            "profile": profile,
            "retry_count": 0,
            "errors": [],
        },
        config,
    )
    return snapshot_payload(await graph.aget_state(config))


async def resume_run(run_id: str, payload: dict) -> dict:
    config = graph_config(run_id)
    snapshot = await graph.aget_state(config)
    if not snapshot.values:
        raise KeyError(run_id)
    has_interrupt = any(task.interrupts for task in snapshot.tasks)
    if has_interrupt:
        await graph.ainvoke(Command(resume=payload), config)
    elif snapshot.next:
        await graph.ainvoke(None, config)
    else:
        raise ValueError("当前运行没有可继续的步骤")
    return snapshot_payload(await graph.aget_state(config))


async def optimize_run(
    run_id: str,
    issue_indexes: list[int] | None,
    draft_override: dict | None,
) -> dict:
    config = graph_config(run_id)
    snapshot = await graph.aget_state(config)
    if not snapshot.values:
        raise KeyError(run_id)

    values = snapshot.values
    review = values.get("review") or {}
    all_issues = review.get("issues") or []
    if not all_issues:
        raise ValueError("当前没有可优化的审核建议")

    if issue_indexes:
        unique_indexes = list(dict.fromkeys(issue_indexes))
        if any(index < 0 or index >= len(all_issues) for index in unique_indexes):
            raise ValueError("审核建议索引无效")
        selected_issues = [all_issues[index] for index in unique_indexes]
    else:
        selected_issues = all_issues

    current_draft = ContentGenerator._finalize_draft(
        draft_override or values.get("draft") or {}
    )
    note_lookup = {
        note["note_id"]: note for note in values.get("candidate_notes", [])
    }
    notes = [
        note_lookup[note_id]
        for note_id in values.get("selected_note_ids", [])
        if note_id in note_lookup
    ]
    optimized_draft = await generator.optimize(
        values["profile"],
        values["selected_type"],
        current_draft,
        selected_issues,
        notes,
    )
    optimized_review = await generator.review(values["profile"], optimized_draft, notes)
    await graph.aupdate_state(
        config,
        {"draft": optimized_draft, "review": optimized_review},
        as_node="review_content",
    )
    return snapshot_payload(await graph.aget_state(config))


async def get_run(run_id: str) -> dict:
    snapshot = await graph.aget_state(graph_config(run_id))
    if not snapshot.values:
        raise KeyError(run_id)
    return snapshot_payload(snapshot)


async def publish_run(run_id: str, payload: dict) -> dict:
    config = graph_config(run_id)
    snapshot = await graph.aget_state(config)
    if not snapshot.values:
        raise KeyError(run_id)

    values = snapshot.values
    if not values.get("review") or not values.get("draft"):
        raise ValueError("内容尚未完成生成和审核")
    if (values.get("publish_result") or {}).get("status") == "published":
        raise ValueError("该内容已经发布，请勿重复提交")

    draft_images = {
        str(page.get("image_url"))
        for page in values["draft"].get("visual_pages", [])
        if page.get("image_url")
    }
    if any(image not in draft_images for image in payload["images"]):
        raise ValueError("发布图片必须来自当前勾选的参考笔记")

    login = await source.check_login()
    if not login.get("connected"):
        raise PermissionError(str(login.get("detail") or "小红书 MCP 尚未登录"))

    mcp_result = await source.publish_image_text(
        run_id=run_id,
        title=payload["title"],
        content=payload["content"],
        topics=payload["topics"],
        images=payload["images"],
        visibility=payload["visibility"],
        is_original=payload["is_original"],
    )
    publish_result = {
        "status": "published",
        "published_at": datetime.now(timezone.utc).isoformat(),
        "account_name": login.get("account_name") or values["profile"].get("account_name"),
        "title": payload["title"],
        "image_count": len(payload["images"]),
        "mcp_result": mcp_result,
    }
    await graph.aupdate_state(
        config,
        {"publish_result": publish_result},
        as_node="review_content",
    )
    return snapshot_payload(await graph.aget_state(config))
