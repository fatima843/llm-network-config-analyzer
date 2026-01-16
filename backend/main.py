from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.schemas.output_schema import AnalyzeRequest, AnalyzeResponse, RagHit
from backend.pipeline.orchestrator import analyze
from backend.config import settings

app = FastAPI(title="LLM-Based Network Configuration Analyzer", version="0.3")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STRATEGIES = [
    "zero_shot",
    "few_shot",
    "cot_structured",
    "few_shot_cot",
    "tool_based",
    "parallelization",
    "evaluator_optimizer",
    "self_critique",
    "agentic_controller",
]

@app.get("/health")
def health():
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "ollama_model": settings.ollama_model,
        "openai_model": settings.openai_model,
        "docs_dir": settings.docs_dir,
        "rag": "enabled (required)",
        "strategies": STRATEGIES,
    }

@app.get("/strategies")
def strategies():
    return {"strategies": STRATEGIES}

@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_route(req: AnalyzeRequest):
    out = analyze(req.config_text, req.objective, req.notes, req.strategy, rag=req.rag)
    rag_hits = [RagHit(**h) for h in out.get("rag_hits", [])]
    return AnalyzeResponse(
        mode=out["mode"],
        strategy=out["strategy"],
        llm_provider=out["llm_provider"],
        llm_model=out["llm_model"],
        llm_raw=out["llm_raw"],
        llm_json=out.get("llm_json"),
        parsed_config=out["parsed_config"],
        tool_report=out["tool_report"],
        rag_hits=rag_hits,
        issues=out.get("issues")
    )
