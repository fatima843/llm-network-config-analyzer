from __future__ import annotations
import json
from typing import Any, Dict
import requests
from backend.config import settings

def call_llm(prompt: str) -> Dict[str, Any]:
    if settings.llm_provider == "mock":
        return _mock(prompt)
    if settings.llm_provider == "ollama":
        return _ollama(prompt)
    if settings.llm_provider == "openai":
        return _openai(prompt)
    return {"provider": settings.llm_provider, "model": "unknown", "text": "Unknown LLM_PROVIDER."}

def _mock(prompt: str) -> Dict[str, Any]:
    payload = {
        "summary": "Mock output (for wiring tests).",
        "checks_performed": ["tools executed", "rag executed (if docs exist)"],
        "issues": [],
        "assumptions": [],
        "limitations": ["Mock provider does not interpret configs."]
    }
    return {"provider":"mock", "model":"mock", "text": json.dumps(payload, indent=2)}

def _ollama(prompt: str) -> Dict[str, Any]:
    url = settings.ollama_base_url.rstrip("/") + "/api/generate"
    r = requests.post(url, json={
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": settings.temperature, "num_predict": settings.max_tokens}
    }, timeout=240)
    r.raise_for_status()
    data=r.json()
    return {"provider":"ollama", "model": settings.ollama_model, "text": data.get("response","")}

def _openai(prompt: str) -> Dict[str, Any]:
    if not settings.openai_api_key:
        return {"provider":"openai", "model": settings.openai_model, "text":"OPENAI_API_KEY not set."}
    url="https://api.openai.com/v1/chat/completions"
    headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type":"application/json"}
    r=requests.post(url, headers=headers, json={
        "model": settings.openai_model,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "messages": [
            {"role":"system","content":"You are a network configuration analyzer."},
            {"role":"user","content": prompt}
        ]
    }, timeout=240)
    r.raise_for_status()
    data=r.json()
    return {"provider":"openai", "model": settings.openai_model, "text": data["choices"][0]["message"]["content"]}
