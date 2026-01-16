from __future__ import annotations
import re
from typing import Dict, Any, Tuple

_SECRET_PATTERNS = [
    re.compile(r"(password\s+)(\S+)", re.IGNORECASE),
    re.compile(r"(secret\s+)(\S+)", re.IGNORECASE),
    re.compile(r"(key\s+)(\S+)", re.IGNORECASE),
]

def mask_secrets(text: str) -> Tuple[str, Dict[str, Any]]:
    masked=text
    redactions=0
    for pat in _SECRET_PATTERNS:
        def repl(m):
            nonlocal redactions
            redactions += 1
            return m.group(1) + "<REDACTED>"
        masked = pat.sub(repl, masked)
    return masked, {"redactions": redactions}

def normalize(text: str) -> str:
    text = text.replace("\r\n","\n").replace("\r","\n")
    text = "\n".join([ln.rstrip() for ln in text.split("\n")])
    return text.strip() + "\n"

def preprocess(config_text: str, objective: str | None = None, notes: str | None = None) -> Dict[str, Any]:
    cfg, sec = mask_secrets(config_text)
    return {
        "config_text": normalize(cfg),
        "objective": normalize(objective) if objective else None,
        "notes": normalize(notes) if notes else None,
        "preprocess": sec,
    }
