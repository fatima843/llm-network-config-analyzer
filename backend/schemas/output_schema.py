from __future__ import annotations
from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, Field

class RagHit(BaseModel):
    doc_id: str
    chunk_id: str
    score: float
    text: str

class AnalyzeRequest(BaseModel):
    config_text: str = Field(..., description="Cisco-like configuration text. May include multiple devices via 'hostname'.")
    objective: Optional[str] = Field(None, description="Optional objective/intent.")
    notes: Optional[str] = Field(None, description="Optional plaintext context.")
    strategy: str = Field("zero_shot", description="Prompt strategy id.")
    rag: bool = Field(True, description="Use RAG (project requires RAG; may disable for debugging).")

class AnalyzeResponse(BaseModel):
    mode: Literal["json","text","mixed"] = "mixed"
    strategy: str
    llm_provider: str
    llm_model: str
    llm_raw: str
    llm_json: Optional[Dict[str, Any]] = None
    parsed_config: Dict[str, Any]
    tool_report: Dict[str, Any]
    rag_hits: List[RagHit] = []
    issues: Optional[List[Dict[str, Any]]] = None
