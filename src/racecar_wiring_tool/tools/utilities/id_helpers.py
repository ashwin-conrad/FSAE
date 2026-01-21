"""Helper functions for ensuring proper ID prefixes."""


def ensure_device_type_id(id_str: str) -> str:
    """Ensure device type ID has D: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("D:"):
        return id_str
    return f"D:{id_str}"


def ensure_connector_type_id(id_str: str) -> str:
    """Ensure connector type ID has C: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("C:"):
        return id_str
    return f"C:{id_str}"


def ensure_port_id(id_str: str) -> str:
    """Ensure port ID has P: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("P:"):
        return id_str
    return f"P:{id_str}"


def ensure_pin_id(id_str: str) -> str:
    """Ensure pin ID has X: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("X:"):
        return id_str
    return f"X:{id_str}"


def ensure_net_id(id_str: str) -> str:
    """Ensure net ID has W: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("W:"):
        return id_str
    return f"W:{id_str}"


def ensure_device_instance_id(id_str: str) -> str:
    """Ensure device instance ID has D: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("D:"):
        return id_str
    return f"D:{id_str}"


def ensure_view_id(id_str: str) -> str:
    """Ensure view ID has V: prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("V:"):
        return id_str
    return f"V:{id_str}"


def renumber_ports(ports: list) -> list:
    """Renumber port IDs sequentially (P:1, P:2, ...)."""
    for idx, port in enumerate(ports, start=1):
        port["id"] = f"P:{idx}"
    return ports


def renumber_pins(pins: list) -> list:
    """Renumber pin IDs sequentially (X:1, X:2, ...)."""
    for idx, pin in enumerate(pins, start=1):
        pin["id"] = f"X:{idx}"
    return pins


def renumber_view_edges(edges: list) -> list:
    """Renumber view edge IDs sequentially (E:1, E:2, ...)."""
    for idx, edge in enumerate(edges, start=1):
        edge["id"] = f"E:{idx}"
    return edges


def generate_waypoint_id(edge_id: str, waypoint_idx: int) -> str:
    """Generate waypoint ID from edge ID and index."""
    return f"{edge_id}-WP:{waypoint_idx}"
