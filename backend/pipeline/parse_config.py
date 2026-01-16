from __future__ import annotations
from typing import Any, Dict
from backend.tools.parse_tools import config_parse_basic

def parse_config(config_text: str) -> Dict[str, Any]:
    return config_parse_basic(config_text)
