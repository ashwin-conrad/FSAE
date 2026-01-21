from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Tuple

DEVICE_TYPES_SHEET = "DeviceTypes"
DEVICE_INSTANCES_SHEET = "DeviceInstances"
NETS_SHEET = "Nets"
CONNECTIONS_SHEET = "Connections"

PROP_PREFIX = "prop:"
EXT_PREFIX = "ext:"

DEVICE_TYPE_COLUMNS = [
    "id",
    "label",
    "device_class",
    "subclass",
    "safety_critical",
    "description",
    "tags",
]
DEVICE_INSTANCE_COLUMNS = [
    "id",
    "label",
    "device_type_id",
    "reference_designator",
    "location.x",
    "location.y",
    "location.z",
    "location.zone",
]
NET_COLUMNS = [
    "id",
    "label",
    "signal_role",
    "electrical_class",
    "voltage_domain",
]
CONNECTION_COLUMNS = [
    "net_id",
    "device_instance_id",
    "port_id",
    "pin_id",
]


def gather_dict_columns(items: Dict[str, Dict[str, Any]], field_name: str) -> List[str]:
    columns: set[str] = set()
    for obj in items.values():
        payload = obj.get(field_name) or {}
        if isinstance(payload, dict):
            for key in payload.keys():
                columns.add(str(key))
    return sorted(columns)


def build_header(
    base_columns: Sequence[str],
    prop_columns: Iterable[str],
    ext_columns: Iterable[str],
) -> List[str]:
    return (
        list(base_columns)
        + [f"{PROP_PREFIX}{name}" for name in prop_columns]
        + [f"{EXT_PREFIX}{name}" for name in ext_columns]
    )


def normalize_header(row: Sequence[Any]) -> List[str]:
    return [str(col).strip() if col is not None else "" for col in row]


def col_index(header: Sequence[str], name: str) -> int | None:
    try:
        return list(header).index(name)
    except ValueError:
        return None


def parse_tags(cell: Any) -> List[str] | None:
    if cell is None:
        return None
    text = str(cell).strip()
    if not text:
        return None
    return [token.strip() for token in text.split(",") if token.strip()]


def format_tags(tags: Iterable[Any]) -> str:
    return ",".join(str(tag) for tag in tags)


def parse_prefixed_columns(
    header: Sequence[str],
    row: Sequence[Any],
    *,
    base_columns: Iterable[str],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    base_set = set(base_columns)
    properties: Dict[str, Any] = {}
    extensions: Dict[str, Any] = {}

    for col_idx, col_name in enumerate(header):
        if not col_name or col_name in base_set:
            continue
        value = row[col_idx]
        if value is None or value == "":
            continue
        if col_name.startswith(PROP_PREFIX):
            key = col_name[len(PROP_PREFIX) :]
            properties[key] = value
        elif col_name.startswith(EXT_PREFIX):
            key = col_name[len(EXT_PREFIX) :]
            extensions[key] = value
        else:
            extensions[col_name] = value
    return properties, extensions

