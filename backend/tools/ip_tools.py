from __future__ import annotations
import ipaddress
from typing import Any, Dict, List

def ip_subnet_validate(parsed_config: Dict[str, Any]) -> Dict[str, Any]:
    invalid=[]
    normalized=[]
    subnets=set()
    ip_seen={}
    duplicates=[]
    for dev in parsed_config.get("devices", []):
        hn=dev.get("hostname","DEVICE")
        for iface in dev.get("interfaces", []):
            ip=iface.get("ip"); mask=iface.get("mask")
            if not ip or not mask:
                continue
            try:
                prefix=ipaddress.IPv4Network(f"0.0.0.0/{mask}", strict=False).prefixlen
                intf=ipaddress.IPv4Interface(f"{ip}/{prefix}")
                subnet=str(intf.network)
                subnets.add(subnet)
                entry={"hostname":hn,"interface":iface["name"],"ip":str(intf.ip),"mask":mask,"prefix":prefix,"subnet":subnet,"shutdown":iface.get("shutdown",False)}
                normalized.append(entry)
                if entry["ip"] in ip_seen:
                    duplicates.append({"ip": entry["ip"], "seen_on":[ip_seen[entry["ip"]], entry]})
                else:
                    ip_seen[entry["ip"]]=entry
            except Exception as e:
                invalid.append({"hostname":hn,"interface":iface["name"],"ip":ip,"mask":mask,"error":str(e)})
    return {"invalid_ip_entries": invalid, "normalized_interfaces": normalized, "subnets": sorted(subnets), "duplicate_ips": duplicates}
