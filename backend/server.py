"""
FastAPI Server: SSE Event Streaming, Research API, Document Ingestion, and Static Frontend Serving
"""
import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from backend import __version__ as APP_VERSION
    from backend.decorators import event_bus, registry
    from backend.rag_engine import rag_store
    from backend.agents import run_full_office_research
    from backend.llm_manager import llm_manager
    from backend.paths import get_frontend_dir
    from backend.sentiment_analyzer import analyze_query_sentiment_async, strip_conversational_wrappers
except ImportError:
    APP_VERSION = "1.2.0"
    from decorators import event_bus, registry
    from rag_engine import rag_store
    from agents import run_full_office_research
    from llm_manager import llm_manager
    from paths import get_frontend_dir
    from sentiment_analyzer import analyze_query_sentiment_async, strip_conversational_wrappers


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    # Auto-detect local Ollama installation/models on startup without blocking reloader
    try:
        await llm_manager.discover_ollama(auto_start=True)
    except Exception:
        pass
    yield


app = FastAPI(title="Munder Difflin Research Hive", version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = str(get_frontend_dir())

class AnalyzeQueryRequest(BaseModel):
    query: str

class ResearchRequest(BaseModel):
    query: str
    clean_topic: Optional[str] = None
    sentiment_analysis: Optional[Dict[str, Any]] = None
    confirmed: bool = False

class IngestRequest(BaseModel):
    doc_id: str
    title: str
    content: str
    collection: str = "academic_papers"

class ProviderAuthRequest(BaseModel):
    provider_id: str
    api_key: str
    selected_model: Optional[str] = None
    custom_base_url: Optional[str] = None

class ProviderPatchRequest(BaseModel):
    enabled: Optional[bool] = None
    selected_model: Optional[str] = None

class OllamaScanRequest(BaseModel):
    auto_start: bool = True

class OllamaSelectRequest(BaseModel):
    model: str = "auto_efficient"
    enabled: Optional[bool] = None

class StrategyRequest(BaseModel):
    strategy: str

# ─────────────────────────────────────────────────────────────────────────────
# 1. Server-Sent Events (SSE) Endpoint for Real-time UI updates
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/office/events")
async def stream_office_events(request: Request):
    """Pushes agent movements, thoughts, and retrieval logs to the UI in real time."""
    async def event_generator():
        queue = event_bus.subscribe()
        try:
            while True:
                # Check client disconnect
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=20.0)
                    payload = {
                        "agent_id": event.agent_id,
                        "status": event.status,
                        "action_log": event.action_log,
                        "desk_id": event.desk_id,
                        "progress": event.progress,
                        "overall_progress": event.overall_progress,
                        "data": event.data,
                        "timestamp": event.timestamp
                    }
                    yield f"data: {json.dumps(payload)}\n\n"
                except asyncio.TimeoutError:
                    # Keep-alive heartbeat
                    yield ": heartbeat\n\n"
        finally:
            event_bus.unsubscribe(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# ─────────────────────────────────────────────────────────────────────────────
# 2. Research Trigger & Latest Endpoint
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/api/research/analyze")
async def analyze_research_query(req: AnalyzeQueryRequest):
    query = req.query.strip()
    if not query:
        return {"error": "Query cannot be empty"}
    return await analyze_query_sentiment_async(query)

@app.post("/api/research")
async def trigger_research(req: ResearchRequest, background_tasks: BackgroundTasks):
    query = req.query.strip()
    if not query:
        return {"error": "Query cannot be empty"}

    sa = dict(req.sentiment_analysis) if isinstance(req.sentiment_analysis, dict) else await analyze_query_sentiment_async(query)
    if req.clean_topic and req.clean_topic.strip():
        recleaned = strip_conversational_wrappers(req.clean_topic.strip())
        resolved_topic = recleaned["clean_topic"] or req.clean_topic.strip()
        sa["clean_topic"] = resolved_topic
        sa["has_valid_subject"] = bool(resolved_topic)

    if (sa.get("needs_confirmation") or not sa.get("has_valid_subject")) and not req.confirmed:
        return {
            "status": "needs_confirmation",
            "query": query,
            "sentiment_analysis": sa,
        }

    clean_topic = (sa.get("clean_topic") or "").strip()
    if not sa.get("has_valid_subject") or not clean_topic:
        return {
            "status": "needs_clarification",
            "error": "No concrete research subject found — please enter the topic you want investigated.",
            "sentiment_analysis": sa,
        }

    # Run pipeline in background task using only the verified clean subject + sentiment lens
    background_tasks.add_task(run_full_office_research, clean_topic, sa)
    return {
        "status": "started",
        "query": clean_topic,
        "raw_query": query,
        "sentiment_analysis": sa,
    }

@app.get("/api/research/latest")
async def get_latest_research():
    try:
        from backend import agents as ag
    except ImportError:
        import agents as ag
    if ag.latest_research_payload:
        return ag.latest_research_payload
    return {"status": "none", "message": "No research run yet"}

# ─────────────────────────────────────────────────────────────────────────────
# 3. Agents & Hive Status Endpoint
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/agents")
async def list_agents():
    hive_agents = []
    if registry.boss_agent:
        b = registry.boss_agent
        hive_agents.append({
            "name": b.name,
            "role": b.role,
            "desk_id": b.desk_id,
            "avatar": b.avatar,
            "is_boss": True
        })
    for e in registry.employees.values():
        hive_agents.append({
            "name": e.name,
            "role": e.role,
            "desk_id": e.desk_id,
            "avatar": e.avatar,
            "collection": e.collection,
            "is_boss": False
        })
    return {"agents": hive_agents}

# ─────────────────────────────────────────────────────────────────────────────
# 4. Custom Document Ingestion into RAG Collections
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/api/documents")
@app.post("/api/ingest")
async def ingest_document(doc: IngestRequest):
    col = rag_store.get_collection(doc.collection)
    col.add_document(doc_id=doc.doc_id, title=doc.title, content=doc.content)
    return {
        "status": "ingested",
        "doc_id": doc.doc_id,
        "collection": doc.collection,
        "total_chunks_in_collection": len(col.chunks)
    }

@app.get("/api/collections")
async def list_collections():
    cols = {}
    for name, c in rag_store.collections.items():
        cols[name] = {
            "chunk_count": len(c.chunks),
            "documents": list(set(chunk.doc_id for chunk in c.chunks))
        }
    return cols

# ─────────────────────────────────────────────────────────────────────────────
# 4b. Multi-Provider AI Engines & Smart Load Balancer API
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/llm/status")
async def get_llm_status():
    """Returns live Ollama auto-detection, authenticated Cloud APIs (masked), and load balancer telemetry."""
    return llm_manager.get_status()

@app.post("/api/llm/ollama/scan")
async def scan_ollama_system(req: Optional[OllamaScanRequest] = None):
    """Scans system binaries, disk manifests, and HTTP daemon to auto-connect Ollama."""
    auto_start = req.auto_start if req else True
    await llm_manager.discover_ollama(auto_start=auto_start)
    return llm_manager.get_status()

@app.post("/api/llm/ollama/select")
async def select_ollama_model(req: OllamaSelectRequest):
    """Switches between automatic efficient selection or a manual Ollama model."""
    res = llm_manager.configure_provider("ollama", enabled=req.enabled, selected_model=req.model)
    return {**res, "status": llm_manager.get_status()}

@app.post("/api/llm/provider")
async def authenticate_cloud_provider(req: ProviderAuthRequest):
    """Verifies an API key (Google Gemini, Groq, OpenAI, OpenRouter), saves safely to .env, and activates it."""
    res = await llm_manager.authenticate_provider(
        provider_id=req.provider_id,
        api_key=req.api_key,
        selected_model=req.selected_model,
        custom_base_url=req.custom_base_url,
    )
    return {**res, "status": llm_manager.get_status()}

@app.patch("/api/llm/provider/{provider_id}")
async def patch_cloud_provider(provider_id: str, req: ProviderPatchRequest):
    """Toggles a provider on/off or switches its active model."""
    res = llm_manager.configure_provider(
        provider_id=provider_id,
        enabled=req.enabled,
        selected_model=req.selected_model,
    )
    return {**res, "status": llm_manager.get_status()}

@app.delete("/api/llm/provider/{provider_id}")
async def remove_cloud_provider(provider_id: str):
    """Removes a stored API key from .env and deactivates the provider."""
    res = llm_manager.remove_provider(provider_id)
    return {**res, "status": llm_manager.get_status()}

@app.post("/api/llm/strategy")
async def set_load_balancer_strategy(req: StrategyRequest):
    """Updates the Smart Manager workload balancing strategy."""
    res = llm_manager.set_strategy(req.strategy)
    return {**res, "status": llm_manager.get_status()}

# ─────────────────────────────────────────────────────────────────────────────
# 5. Static Frontend Serving
# ─────────────────────────────────────────────────────────────────────────────

if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
