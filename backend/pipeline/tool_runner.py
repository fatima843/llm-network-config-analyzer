from __future__ import annotations

from typing import Any, Dict

from backend.tools.ip_tools import ip_subnet_validate
from backend.tools.overlap_tools import subnet_overlap_check
from backend.tools.route_tools import static_route_sanity_check
from backend.tools.acl_tools import acl_logic_check_basic
from backend.tools.ospf_tools import ospf_consistency_check_basic
from backend.tools.reachability_tools import reachability_graph_check


def run_tools(parsed_config: Dict[str, Any], objective: str | None) -> Dict[str, Any]:
    ipr = ip_subnet_validate(parsed_config)

    overlap = subnet_overlap_check(ipr.get("subnets", []))

    routes = static_route_sanity_check(parsed_config, ipr.get("normalized_interfaces", []))

    acl = acl_logic_check_basic(parsed_config)

    ospf = ospf_consistency_check_basic(parsed_config, ipr.get("normalized_interfaces", []))

    reach = reachability_graph_check(
        parsed_config,
        ipr,
        routes,
        acl,
        objective,
    )

    return {
        "ip_subnet_validate": ipr,
        "subnet_overlap_check": overlap,
        "static_route_sanity_check": routes,
        "acl_logic_check_basic": acl,
        "ospf_consistency_check_basic": ospf,
        "reachability_graph_check": reach,
    }
