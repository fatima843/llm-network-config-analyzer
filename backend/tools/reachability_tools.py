from __future__ import annotations
import re
from typing import Any, Dict, List, Set

def _parse_allowed_vlans(allowed: str) -> Set[int]:
    s=set()
    if not allowed: return s
    allowed=allowed.strip().lower()
    if allowed == "all": return set()
    for part in allowed.split(","):
        part=part.strip()
        if "-" in part:
            a,b=part.split("-",1)
            try:
                a=int(a); b=int(b)
                for v in range(min(a,b), max(a,b)+1): s.add(v)
            except: pass
        else:
            try: s.add(int(part))
            except: pass
    return s

def reachability_graph_check(parsed_config: Dict[str, Any],
                             ip_report: Dict[str, Any],
                             route_report: Dict[str, Any],
                             acl_report: Dict[str, Any],
                             objective: str | None) -> Dict[str, Any]:
    normalized = ip_report.get("normalized_interfaces", [])
    # connected subnets per router
    conn={}
    for e in normalized:
        conn.setdefault(e["hostname"], set()).add(e["subnet"])

    routers=[d.get("hostname","DEVICE") for d in parsed_config.get("devices",[])]
    # router-router links via shared subnet
    links=[]
    for i in range(len(routers)):
        for j in range(i+1,len(routers)):
            shared = conn.get(routers[i], set()).intersection(conn.get(routers[j], set()))
            for s in shared:
                links.append({"r1":routers[i],"r2":routers[j],"subnet":s})

    # VLAN SVIs per router
    vlan_svis=[]
    trunk_constraints=[]
    for dev in parsed_config.get("devices", []):
        hn=dev.get("hostname","DEVICE")
        trunks=[i for i in dev.get("interfaces",[]) if i.get("switchport_mode")=="trunk" and i.get("trunk_allowed")]
        if trunks:
            sets=[_parse_allowed_vlans(t["trunk_allowed"]) for t in trunks]
            allowed=sets[0]
            for st in sets[1:]:
                if allowed and st: allowed = allowed.intersection(st)
                elif st: allowed = st
            trunk_constraints.append({"hostname":hn,"allowed_vlans":sorted(allowed) if allowed else [],"trunk_count":len(trunks)})

        for iface in dev.get("interfaces", []):
            m=re.match(r"vlan(\d+)$", iface.get("name",""), re.IGNORECASE)
            if m and iface.get("ip") and iface.get("mask"):
                vlan_svis.append({"hostname":hn,"vlan":int(m.group(1)),"interface":iface["name"]})

    reach=[]
    asym=[]
    if objective:
        m=re.search(r"vlan\s*(\d+).+vlan\s*(\d+)", objective, re.IGNORECASE)
        if m:
            vsrc=int(m.group(1)); vdst=int(m.group(2))
            src_r=[x["hostname"] for x in vlan_svis if x["vlan"]==vsrc]
            dst_r=[x["hostname"] for x in vlan_svis if x["vlan"]==vdst]
            status="unknown"
            reasons=[]
            if not src_r:
                status="no"; reasons.append(f"Missing SVI for VLAN{vsrc}")
            if not dst_r:
                status="no"; reasons.append(f"Missing SVI for VLAN{vdst}")

            for tc in trunk_constraints:
                allowed=set(tc["allowed_vlans"])
                if allowed and (vsrc not in allowed or vdst not in allowed):
                    status="no"
                    reasons.append(f"Trunk allowed VLANs on {tc['hostname']} exclude VLAN{vsrc} or VLAN{vdst}")

            if acl_report.get("shadowed_rules"):
                reasons.append("ACL shadowing detected (may block intended traffic).")
            if route_report.get("next_hop_not_on_connected_subnet"):
                reasons.append("Static route next-hop not on connected subnet detected (may break forwarding).")

            if status=="unknown":
                if set(src_r).intersection(dst_r):
                    status="yes"; reasons.append("Both VLANs terminate on same device; L3 forwarding is possible.")
                else:
                    if links:
                        status="partial"; reasons.append("VLANs on different devices; routers share a connected subnet. Path depends on static routes and ACLs.")
                    else:
                        status="no"; reasons.append("No inter-router connected subnet detected.")
            reach.append({"src":f"VLAN{vsrc}","dst":f"VLAN{vdst}","status":status,"reason_chain":reasons})

            # very hard case: routing asymmetry hint
            if status in ("partial","yes") and route_report.get("next_hop_not_on_connected_subnet"):
                asym.append({"note":"Potential asymmetric routing (return path may be missing/invalid)."})
    return {
        "router_links": links,
        "vlan_svis": vlan_svis,
        "trunk_constraints": trunk_constraints,
        "reachability": reach,
        "asymmetric_paths": asym
    }
