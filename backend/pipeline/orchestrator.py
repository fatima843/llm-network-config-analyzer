from __future__ import annotations
import os
from typing import Any, Dict, List, Optional
from backend.config import settings
from backend.pipeline.preprocess import preprocess
from backend.pipeline.parse_config import parse_config
from backend.pipeline.tool_runner import run_tools
from backend.tools.rag_tools import rag_retrieve_local
from backend.pipeline.prompt_builder import build_prompt
from backend.pipeline.llm_client import call_llm
from backend.pipeline.validate_output import extract_llm_json

def analyze(config_text: str, objective: Optional[str], notes: Optional[str], strategy: str, rag: bool=True) -> Dict[str, Any]:
    pre = preprocess(config_text, objective, notes)
    parsed = parse_config(pre["config_text"])
    tools = run_tools(parsed, pre.get("objective"))

    rag_hits=[]
    # RAG is mandatory by your spec; keep flag for debugging
    if rag:
        query_parts=[]
        if pre.get("objective"): query_parts.append(pre["objective"])
        # add query hints from tool outputs
        if tools.get("subnet_overlap_check", {}).get("count", 0) > 0:
            query_parts.append("overlapping subnets CIDR fix")
        if tools.get("acl_logic_check_basic", {}).get("shadowed_rules"):
            query_parts.append("ACL shadowing rule order")
        if tools.get("ospf_consistency_check_basic", {}).get("interfaces_not_advertised"):
            query_parts.append("OSPF network statement wildcard mask matching")
        if tools.get("static_route_sanity_check", {}).get("next_hop_not_on_connected_subnet"):
            query_parts.append("static route next hop reachable connected subnet")
        query=" | ".join(query_parts) if query_parts else "network troubleshooting routing vlan acl ospf"
        rag_out = rag_retrieve_local(query=query, docs_dir=settings.docs_dir, k=settings.rag_top_k, max_chars=settings.rag_max_chars)
        rag_hits = rag_out.get("hits", [])
        tools["rag_retrieve_local"] = {"query": query, "hits_meta": [{"doc_id":h["doc_id"],"chunk_id":h["chunk_id"],"score":h["score"]} for h in rag_hits]}

    prompt = build_prompt(
        strategy=strategy,
        prompts_dir=os.path.join(os.path.dirname(__file__), "..", "prompts"),
        config_text=pre["config_text"],
        parsed_config=parsed,
        tool_report=tools,
        objective=pre.get("objective"),
        notes=pre.get("notes"),
        rag_hits=rag_hits
    )
    llm = call_llm(prompt)
    llm_json, mode = extract_llm_json(llm["text"])
    return {
        "mode": mode if llm_json else "text",
        "strategy": strategy,
        "llm_provider": llm["provider"],
        "llm_model": llm["model"],
        "llm_raw": llm["text"],
        "llm_json": llm_json,
        "parsed_config": parsed,
        "tool_report": tools,
        "rag_hits": rag_hits,
        "issues": llm_json.get("issues") if isinstance(llm_json, dict) else None
    }
