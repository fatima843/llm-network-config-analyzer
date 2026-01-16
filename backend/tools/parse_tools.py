from __future__ import annotations
import re
from typing import Any, Dict, List

HOST_RE = re.compile(r"^\s*hostname\s+(\S+)\s*$", re.IGNORECASE | re.MULTILINE)

def split_devices(config_text: str) -> List[Dict[str, str]]:
    matches = list(HOST_RE.finditer(config_text))
    if not matches:
        return [{"hostname": "DEVICE", "text": config_text}]
    out=[]
    for i,m in enumerate(matches):
        start=m.start()
        end=matches[i+1].start() if i+1<len(matches) else len(config_text)
        out.append({"hostname": m.group(1), "text": config_text[start:end]})
    return out

def _parse_interfaces(text: str) -> List[Dict[str, Any]]:
    blocks=[]
    cur=None
    for ln in text.splitlines():
        m=re.match(r"^\s*interface\s+(\S+)\s*$", ln, re.IGNORECASE)
        if m:
            if cur: blocks.append(cur)
            cur={"name": m.group(1), "lines":[]}
            continue
        if cur is not None:
            cur["lines"].append(ln)
    if cur: blocks.append(cur)

    interfaces=[]
    for b in blocks:
        name=b["name"]
        ip=mask=None
        shutdown=False
        switchport=False
        mode=None
        access_vlan=None
        trunk_allowed=None
        acl_in=None
        acl_out=None
        for ln in b["lines"]:
            m=re.search(r"\bip address\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)", ln, re.IGNORECASE)
            if m: ip,mask=m.group(1),m.group(2)
            if re.match(r"^\s*shutdown\s*$", ln, re.IGNORECASE): shutdown=True
            if re.match(r"^\s*no shutdown\s*$", ln, re.IGNORECASE): shutdown=False
            if re.match(r"^\s*switchport\b", ln, re.IGNORECASE): switchport=True
            m=re.search(r"switchport mode\s+(\S+)", ln, re.IGNORECASE)
            if m: mode=m.group(1).lower()
            m=re.search(r"switchport access vlan\s+(\d+)", ln, re.IGNORECASE)
            if m: access_vlan=int(m.group(1))
            m=re.search(r"switchport trunk allowed vlan\s+(.+)$", ln, re.IGNORECASE)
            if m: trunk_allowed=m.group(1).strip()
            m=re.search(r"ip access-group\s+(\S+)\s+in", ln, re.IGNORECASE)
            if m: acl_in=m.group(1)
            m=re.search(r"ip access-group\s+(\S+)\s+out", ln, re.IGNORECASE)
            if m: acl_out=m.group(1)
        interfaces.append({
            "name": name, "ip": ip, "mask": mask, "shutdown": shutdown,
            "switchport": switchport, "switchport_mode": mode,
            "access_vlan": access_vlan, "trunk_allowed": trunk_allowed,
            "acl_in": acl_in, "acl_out": acl_out
        })
    return interfaces

def _parse_vlans(text: str) -> List[Dict[str, Any]]:
    out=[]
    for m in re.finditer(r"^\s*vlan\s+(\d+)\s*$", text, re.IGNORECASE | re.MULTILINE):
        vid=int(m.group(1))
        seg=text[m.end(): m.end()+300]
        nm=re.search(r"^\s*name\s+(.+)$", seg, re.IGNORECASE | re.MULTILINE)
        out.append({"id": vid, "name": nm.group(1).strip() if nm else None})
    return out

def _parse_static_routes(text: str) -> List[Dict[str, Any]]:
    out=[]
    for m in re.finditer(r"^\s*ip route\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\S+)(?:\s+(\d+))?\s*$",
                         text, re.IGNORECASE | re.MULTILINE):
        out.append({"dest": m.group(1), "mask": m.group(2), "next_hop": m.group(3), "distance": int(m.group(4)) if m.group(4) else None})
    return out

def _parse_acls(text: str) -> List[Dict[str, Any]]:
    acls=[]
    numbered={}
    for m in re.finditer(r"^\s*access-list\s+(\d+)\s+(.+)$", text, re.IGNORECASE | re.MULTILINE):
        numbered.setdefault(m.group(1), []).append(m.group(2).strip())
    for num, lines in numbered.items():
        acls.append({"name": num, "type":"numbered", "lines": lines})

    blk_re=re.compile(r"^\s*ip access-list\s+(standard|extended)\s+(\S+)\s*$", re.IGNORECASE | re.MULTILINE)
    for m in blk_re.finditer(text):
        typ=m.group(1).lower()
        name=m.group(2)
        start=m.end()
        nxt=blk_re.search(text, start)
        end=nxt.start() if nxt else len(text)
        block=text[start:end]
        lines=[]
        for ln in block.splitlines():
            ln=ln.strip()
            if not ln or ln=="!": 
                continue
            if re.match(r"^(remark|permit|deny|\d+\s+(permit|deny))\b", ln, re.IGNORECASE):
                lines.append(ln)
        acls.append({"name": name, "type": f"named_{typ}", "lines": lines})
    return acls

def _parse_ospf(text: str) -> List[Dict[str, Any]]:
    out=[]
    for m in re.finditer(r"^\s*router ospf\s+(\d+)\s*$", text, re.IGNORECASE | re.MULTILINE):
        pid=int(m.group(1))
        start=m.end()
        nxt=re.search(r"^\s*router\s+\S+", text[start:], re.IGNORECASE | re.MULTILINE)
        end=start+(nxt.start() if nxt else len(text)-start)
        block=text[start:end]
        nets=[]
        for n in re.finditer(r"^\s*network\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+area\s+(\S+)\s*$",
                             block, re.IGNORECASE | re.MULTILINE):
            nets.append({"ip": n.group(1), "wildcard": n.group(2), "area": n.group(3)})
        out.append({"process_id": pid, "networks": nets})
    return out

def config_parse_basic(config_text: str) -> Dict[str, Any]:
    devices = split_devices(config_text)
    parsed=[]
    for d in devices:
        txt=d["text"]
        parsed.append({
            "hostname": d["hostname"],
            "interfaces": _parse_interfaces(txt),
            "vlans": _parse_vlans(txt),
            "static_routes": _parse_static_routes(txt),
            "acls": _parse_acls(txt),
            "ospf": _parse_ospf(txt),
        })
    return {"devices": parsed, "device_count": len(parsed)}
