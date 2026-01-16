from __future__ import annotations
import re
from typing import Any, Dict, List

def _norm(line: str) -> str:
    line=re.sub(r"\s+"," ", line.strip())
    line=re.sub(r"^\d+\s+","", line)
    return line.lower()

def acl_logic_check_basic(parsed_config: Dict[str, Any]) -> Dict[str, Any]:
    shadowed=[]
    overly_broad=[]
    implicit=[]
    for dev in parsed_config.get("devices", []):
        hn=dev.get("hostname","DEVICE")
        for acl in dev.get("acls", []):
            name=acl.get("name")
            lines=[_norm(x) for x in acl.get("lines",[]) if x.strip()]
            lines=[x for x in lines if not x.startswith("remark")]
            deny_any=None
            for i,ln in enumerate(lines):
                if ln.startswith("deny ip any any") or ln.startswith("deny any any"):
                    deny_any=i; break
            if deny_any is not None:
                for j in range(deny_any+1, len(lines)):
                    if lines[j].startswith("permit"):
                        shadowed.append({"hostname":hn,"acl":name,"deny_index":deny_any,"shadowed_line":lines[j]})
                        break
            for ln in lines:
                if ln.startswith("permit ip any any"):
                    overly_broad.append({"hostname":hn,"acl":name,"line":ln,"type":"permit_ip_any_any"})
                if ln.startswith("deny ip any any"):
                    overly_broad.append({"hostname":hn,"acl":name,"line":ln,"type":"deny_ip_any_any"})
            if any(ln.startswith("permit") for ln in lines) and not any("permit ip any any" in ln for ln in lines):
                implicit.append({"hostname":hn,"acl":name,"note":"Permits exist; other traffic may be blocked by implicit deny."})
    return {"shadowed_rules": shadowed, "overly_broad_rules": overly_broad, "implicit_deny_risk": implicit}
