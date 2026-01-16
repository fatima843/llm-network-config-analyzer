from __future__ import annotations

import ipaddress
from typing import Any, Dict, List, Union


def static_route_sanity_check(
    parsed_config: Dict[str, Any],
    ip_report_or_normalized_interfaces: Union[Dict[str, Any], List[Dict[str, Any]]],
) -> Dict[str, Any]:
    # Accept either the full ip_subnet_validate report dict OR the normalized interfaces list
    if isinstance(ip_report_or_normalized_interfaces, dict):
        normalized_interfaces: List[Dict[str, Any]] = ip_report_or_normalized_interfaces.get("interfaces_with_ips") \
            or ip_report_or_normalized_interfaces.get("normalized_interfaces") \
            or ip_report_or_normalized_interfaces.get("interfaces") \
            or []
    else:
        normalized_interfaces = ip_report_or_normalized_interfaces

    conn: Dict[str, List[ipaddress.IPv4Network]] = {}
    for e in normalized_interfaces:
        hn = e.get("hostname", "device1")
        subnet = e.get("subnet")
        if not subnet:
            ip_cidr = e.get("ip_cidr") or e.get("ip")
            if ip_cidr:
                try:
                    subnet = str(ipaddress.ip_interface(ip_cidr).network)
                except Exception:
                    subnet = None
        if not subnet:
            continue
        try:
            conn.setdefault(hn, []).append(ipaddress.ip_network(subnet, strict=False))
        except Exception:
            continue

    out: Dict[str, Any] = {
        "next_hop_not_on_connected_subnet": [],
        "route_to_connected_network": [],
        "malformed_routes": [],
        "missing_default_route": [],
        "notes": [],
    }

    for dev in parsed_config.get("devices", []):
        hn = dev.get("hostname", "device1")
        connected = conn.get(hn, [])

        has_default = False
        for r in dev.get("static_routes", []):
            dest = r.get("dest")
            mask = r.get("mask")
            if dest is None or mask is None:
                out["malformed_routes"].append({"hostname": hn, "route": r, "error": "missing dest/mask"})
                continue

            try:
                dest_net = ipaddress.IPv4Network(f"{dest}/{mask}", strict=False)
            except Exception as e:
                out["malformed_routes"].append({"hostname": hn, "route": r, "error": str(e)})
                continue

            if str(dest_net.network_address) == "0.0.0.0" and dest_net.prefixlen == 0:
                has_default = True

            if any(dest_net == c for c in connected):
                out["route_to_connected_network"].append({"hostname": hn, "route": r})

            nh_val = r.get("next_hop")
            if nh_val:
                try:
                    nh = ipaddress.IPv4Address(nh_val)
                    if connected and not any(nh in c for c in connected):
                        out["next_hop_not_on_connected_subnet"].append(
                            {
                                "hostname": hn,
                                "route": r,
                                "connected_subnets": [str(c) for c in connected],
                            }
                        )
                except Exception:
                    # next hop might be interface name; ignore
                    pass

        if dev.get("static_routes") and not has_default:
            out["missing_default_route"].append({"hostname": hn})

    return out
