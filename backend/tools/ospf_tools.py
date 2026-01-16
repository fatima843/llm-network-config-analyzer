from __future__ import annotations
import ipaddress
from typing import Any, Dict, List

def _wildcard_to_netmask(wc: str) -> str:
    parts=[int(x) for x in wc.split(".")]
    return ".".join(str(255-p) for p in parts)

def ospf_consistency_check_basic(parsed_config: Dict[str, Any], normalized_interfaces: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_dev={}
    for e in normalized_interfaces:
        by_dev.setdefault(e["hostname"], []).append(e)
    out={"interfaces_not_advertised": [], "wildcard_mismatch": [], "notes": []}
    for dev in parsed_config.get("devices", []):
        hn=dev.get("hostname","DEVICE")
        ifaces=by_dev.get(hn, [])
        for proc in dev.get("ospf", []):
            covered=[]
            for n in proc.get("networks", []):
                try:
                    nm=_wildcard_to_netmask(n["wildcard"])
                    net=ipaddress.IPv4Network(f"{n['ip']}/{nm}", strict=False)
                    covered.append(net)
                except Exception as e:
                    out["wildcard_mismatch"].append({"hostname":hn,"network":n,"error":str(e)})
            for iface in ifaces:
                try:
                    ip=ipaddress.IPv4Address(iface["ip"])
                    if not any(ip in net for net in covered):
                        out["interfaces_not_advertised"].append({"hostname":hn,"interface":iface["interface"],"ip":iface["ip"],"subnet":iface["subnet"],"process_id":proc.get("process_id")})
                except Exception:
                    pass
    if out["interfaces_not_advertised"]:
        out["notes"].append("Some interface IPs are not matched by any OSPF network statement.")
    return out
