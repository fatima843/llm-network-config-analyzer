from __future__ import annotations
from typing import Any, Dict, Optional, Tuple
from backend.utils.json_extract import extract_json

def extract_llm_json(llm_text: str) -> Tuple[Optional[Dict[str, Any]], str]:
    return extract_json(llm_text)
