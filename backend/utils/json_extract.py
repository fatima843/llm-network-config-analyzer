from __future__ import annotations
import json, re
from typing import Any, Dict, Optional, Tuple

_JSON_FENCE = re.compile(r"```json\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)

def extract_json(text: str) -> Tuple[Optional[Dict[str, Any]], str]:
    m = _JSON_FENCE.search(text)
    if m:
        try:
            return json.loads(m.group(1)), "mixed"
        except Exception:
            pass

    brace_blocks=[]
    stack=[]
    start=None
    for i,ch in enumerate(text):
        if ch == "{":
            if not stack:
                start=i
            stack.append("{")
        elif ch == "}" and stack:
            stack.pop()
            if not stack and start is not None:
                brace_blocks.append(text[start:i+1])
                start=None

    for blk in sorted(brace_blocks, key=len, reverse=True)[:5]:
        try:
            js=json.loads(blk)
            return js, "mixed" if blk.strip()!=text.strip() else "json"
        except Exception:
            continue
    return None, "text"
