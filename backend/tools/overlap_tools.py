from __future__ import annotations
import ipaddress
from typing import Any, Dict, List

def subnet_overlap_check(subnets: List[str]) -> Dict[str, Any]:
    nets=[]
    for s in subnets:
        try: nets.append(ipaddress.ip_network(s, strict=False))
        except Exception: pass
    overlaps=[]
    for i in range(len(nets)):
        for j in range(i+1,len(nets)):
            if nets[i].overlaps(nets[j]):
                overlaps.append({"subnet_a": str(nets[i]), "subnet_b": str(nets[j])})
    return {"overlaps": overlaps, "count": len(overlaps)}
