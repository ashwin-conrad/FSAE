"""Helper functions for ensuring proper ID prefixes and generating hierarchical IDs."""


def ensure_device_type_id(id_str: str) -> str:
    """Ensure device type ID has D_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("D_"):
        return id_str
    return f"D_{id_str}"


def ensure_connector_type_id(id_str: str) -> str:
    """Ensure connector type ID has C_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("C_"):
        return id_str
    return f"C_{id_str}"


def ensure_port_id(id_str: str) -> str:
    """Ensure port ID has P_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("P_"):
        return id_str
    return f"P_{id_str}"


def ensure_pin_id(id_str: str) -> str:
    """Ensure pin ID has X_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("X_"):
        return id_str
    return f"X_{id_str}"


def ensure_net_id(id_str: str) -> str:
    """Ensure net ID has W_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("W_"):
        return id_str
    return f"W_{id_str}"


def ensure_device_instance_id(id_str: str) -> str:
    """Ensure device instance ID has D_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("D_"):
        return id_str
    return f"D_{id_str}"


def ensure_view_id(id_str: str) -> str:
    """Ensure view ID has V_ prefix."""
    if not id_str:
        return id_str
    if id_str.startswith("V_"):
        return id_str
    return f"V_{id_str}"


def extract_device_slug(device_id: str) -> str:
    """
    Extract device slug from device type ID.
    
    Args:
        device_id: Device type ID (e.g., 'D_ECU', 'D_SENSOR_TEMP')
    
    Returns:
        Device slug without prefix (e.g., 'ECU', 'SENSOR_TEMP')
    """
    if device_id.startswith("D_"):
        return device_id[2:]
    return device_id


def generate_port_id(device_id: str, port_number: int) -> str:
    """
    Generate hierarchical port ID.
    
    Args:
        device_id: Device type ID (e.g., 'D_ECU')
        port_number: Port number (1-based)
    
    Returns:
        Hierarchical port ID (e.g., 'P_ECU_1')
    """
    device_slug = extract_device_slug(device_id)
    return f"P_{device_slug}_{port_number}"


def generate_pin_id(device_id: str, port_number: int, pin_number: int) -> str:
    """
    Generate hierarchical pin ID.
    
    Args:
        device_id: Device type ID (e.g., 'D_ECU')
        port_number: Port number (1-based)
        pin_number: Pin number (1-based)
    
    Returns:
        Hierarchical pin ID (e.g., 'X_ECU_1_2')
    """
    device_slug = extract_device_slug(device_id)
    return f"X_{device_slug}_{port_number}_{pin_number}"


def renumber_ports(ports: list, device_id: str) -> list:
    """
    Renumber port IDs with hierarchical format (P_Device_1, P_Device_2, ...).
    
    Args:
        ports: List of port objects
        device_id: Parent device type ID
    
    Returns:
        Updated ports list
    """
    device_slug = extract_device_slug(device_id)
    for idx, port in enumerate(ports, start=1):
        port["id"] = f"P_{device_slug}_{idx}"
    return ports


def renumber_pins(pins: list, device_id: str, port_number: int) -> list:
    """
    Renumber pin IDs with hierarchical format (X_Device_Port_1, X_Device_Port_2, ...).
    
    Args:
        pins: List of pin objects
        device_id: Parent device type ID
        port_number: Parent port number
    
    Returns:
        Updated pins list
    """
    device_slug = extract_device_slug(device_id)
    for idx, pin in enumerate(pins, start=1):
        pin["id"] = f"X_{device_slug}_{port_number}_{idx}"
    return pins


def renumber_view_edges(edges: list) -> list:
    """Renumber view edge IDs sequentially (E_1, E_2, ...)."""
    for idx, edge in enumerate(edges, start=1):
        edge["id"] = f"E_{idx}"
    return edges


def generate_waypoint_id(edge_id: str, waypoint_idx: int) -> str:
    """Generate waypoint ID from edge ID and index."""
    return f"{edge_id}-WP_{waypoint_idx}"
