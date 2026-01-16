from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional


PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"


def _safe_json(x: Any) -> str:
    return json.dumps(x, indent=2, ensure_ascii=False)


def build_prompt(
    *,
    strategy: str,
    objective: Optional[str] = None,
    plaintext: Optional[str] = None,
    parsed_config: Dict[str, Any],
    tool_report: Dict[str, Any],
    rag_hits: Optional[list] = None,
    **_ignored: Any,
) -> str:

    """
    Build the final LLM prompt by loading the prompt template
    matching the selected strategy and injecting runtime data.
    """

    template_path = PROMPTS_DIR / f"{strategy}.txt"
    if not template_path.exists():
        raise ValueError(f"Prompt template not found: {template_path}")

    tpl = template_path.read_text(encoding="utf-8")

    replacements = {
        "{{objective}}": objective or "",
        "{{plaintext}}": plaintext or "",
        "{{parsed_config_json}}": _safe_json(parsed_config),
        "{{tool_report_json}}": _safe_json(tool_report),
        "{{rag_hits_json}}": _safe_json(rag_hits or []),
    }

    for k, v in replacements.items():
        tpl = tpl.replace(k, v)

    return tpl
