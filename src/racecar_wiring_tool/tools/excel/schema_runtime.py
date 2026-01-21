"""Schema-driven Excel export/import runtime for structured sheet generation."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


def load_excel_schema(name: str) -> Dict[str, Any]:
    """
    Load an Excel schema by name.
    
    Args:
        name: Schema name (e.g., 'library.device_types')
    
    Returns:
        Parsed schema dictionary
    
    Raises:
        FileNotFoundError: If schema file doesn't exist
    """
    schema_dir = Path(__file__).parent.parent.parent / "library" / "excel"
    schema_path = schema_dir / f"{name}.json"
    
    if not schema_path.exists():
        raise FileNotFoundError(f"Excel schema not found: {schema_path}")
    
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_headers(
    schema: Dict[str, Any],
    data_rows: Optional[List[Dict[str, Any]]] = None
) -> List[str]:
    """
    Build column headers from schema.
    
    Args:
        schema: Excel schema definition
        data_rows: Optional data rows to extract dynamic property/extension columns
    
    Returns:
        List of column headers in order
    """
    headers = []
    
    # Add base columns
    for field in schema.get("base", []):
        headers.append(field["column"])
    
    # Add repeater columns (fixed count)
    for repeater in schema.get("repeaters", []):
        count = repeater.get("count_fixed", 0)
        template = repeater["column_template"]
        for i in range(1, count + 1):
            headers.append(template.format(i=i))
    
    # Add dynamic property columns
    prop_prefix = schema.get("properties_prefix", "prop:")
    ext_prefix = schema.get("extensions_prefix", "ext:")
    
    if data_rows:
        prop_cols = _gather_dict_columns(data_rows, "properties", prop_prefix)
        ext_cols = _gather_dict_columns(data_rows, "extensions", ext_prefix)
        headers.extend(prop_cols)
        headers.extend(ext_cols)
    
    return headers


def _gather_dict_columns(
    data_rows: List[Dict[str, Any]],
    dict_key: str,
    prefix: str
) -> List[str]:
    """
    Gather unique keys from nested dictionaries across all rows.
    
    Args:
        data_rows: List of data objects
        dict_key: Key name for nested dict (e.g., 'properties')
        prefix: Column prefix (e.g., 'prop:')
    
    Returns:
        Sorted list of prefixed column names
    """
    keys: Set[str] = set()
    for row in data_rows:
        if dict_key in row and isinstance(row[dict_key], dict):
            keys.update(row[dict_key].keys())
    return sorted([f"{prefix}{k}" for k in keys])


def render_row_for_export(
    obj: Dict[str, Any],
    schema: Dict[str, Any],
    headers: List[str]
) -> Dict[str, Any]:
    """
    Render a data object as an Excel row based on schema.
    
    Args:
        obj: Data object to export
        schema: Excel schema definition
        headers: Full list of headers (from build_headers)
    
    Returns:
        Dictionary mapping column name to cell value
    """
    row = {}
    
    # Render base columns
    for field in schema.get("base", []):
        column = field["column"]
        path = field["path"]
        value = _get_nested_value(obj, path)
        row[column] = _format_value_for_excel(value, field.get("type"))
    
    # Render repeater columns
    for repeater in schema.get("repeaters", []):
        count = repeater.get("count_fixed", 0)
        template = repeater["column_template"]
        path_template = repeater["path_template"]
        
        for i in range(1, count + 1):
            column = template.format(i=i)
            path = path_template.format(**{"i": i, "i-1": i - 1})
            value = _get_nested_value(obj, path)
            row[column] = _format_value_for_excel(value, repeater.get("type"))
    
    # Render properties
    prop_prefix = schema.get("properties_prefix", "prop:")
    if "properties" in obj and isinstance(obj["properties"], dict):
        for key, value in obj["properties"].items():
            column = f"{prop_prefix}{key}"
            if column in headers:
                row[column] = _format_value_for_excel(value, "string")
    
    # Render extensions
    ext_prefix = schema.get("extensions_prefix", "ext:")
    if "extensions" in obj and isinstance(obj["extensions"], dict):
        for key, value in obj["extensions"].items():
            column = f"{ext_prefix}{key}"
            if column in headers:
                row[column] = _format_value_for_excel(value, "string")
    
    return row


def parse_row_for_import(
    row: Dict[str, Any],
    schema: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Parse an Excel row into a data object based on schema.
    
    Args:
        row: Dictionary of column->value from Excel
        schema: Excel schema definition
    
    Returns:
        Parsed data object
    """
    obj = {}
    
    # Parse base columns
    for field in schema.get("base", []):
        column = field["column"]
        path = field["path"]
        if column in row:
            value = _parse_value_from_excel(row[column], field.get("type"))
            _set_nested_value(obj, path, value)
    
    # Parse repeater columns
    for repeater in schema.get("repeaters", []):
        count = repeater.get("count_fixed", 0)
        template = repeater["column_template"]
        path_template = repeater["path_template"]
        
        for i in range(1, count + 1):
            column = template.format(i=i)
            if column in row:
                path = path_template.format(**{"i": i, "i-1": i - 1})
                value = _parse_value_from_excel(row[column], repeater.get("type"))
                _set_nested_value(obj, path, value)
    
    # Parse properties
    prop_prefix = schema.get("properties_prefix", "prop:")
    properties = {}
    for column, value in row.items():
        if column.startswith(prop_prefix):
            key = column[len(prop_prefix):]
            if value not in (None, ""):
                properties[key] = str(value)
    if properties:
        obj["properties"] = properties
    
    # Parse extensions
    ext_prefix = schema.get("extensions_prefix", "ext:")
    extensions = {}
    for column, value in row.items():
        if column.startswith(ext_prefix):
            key = column[len(ext_prefix):]
            if value not in (None, ""):
                extensions[key] = str(value)
    if extensions:
        obj["extensions"] = extensions
    
    return obj


def _get_nested_value(obj: Dict[str, Any], path: str) -> Any:
    """
    Get value from nested object using path notation.
    
    Examples:
        'id' -> obj['id']
        'ports[0].pin_count' -> obj['ports'][0]['pin_count']
        'port_count' -> len(obj.get('ports', []))
    
    Args:
        obj: Object to traverse
        path: Dot/bracket notation path
    
    Returns:
        Value at path, or None if not found
    """
    # Special case: port_count is derived from ports array length
    if path == "port_count":
        return len(obj.get("ports", []))
    
    # Parse path segments
    current = obj
    segments = _parse_path(path)
    
    for segment in segments:
        if current is None:
            return None
        
        if isinstance(segment, int):
            # Array index
            if isinstance(current, list) and 0 <= segment < len(current):
                current = current[segment]
            else:
                return None
        else:
            # Dictionary key
            if isinstance(current, dict):
                current = current.get(segment)
            else:
                return None
    
    return current


def _set_nested_value(obj: Dict[str, Any], path: str, value: Any) -> None:
    """
    Set value in nested object using path notation.
    
    Creates intermediate dictionaries/arrays as needed.
    
    Args:
        obj: Object to modify
        path: Dot/bracket notation path
        value: Value to set
    """
    segments = _parse_path(path)
    if not segments:
        return
    
    # Navigate to parent
    current = obj
    for segment in segments[:-1]:
        if isinstance(segment, int):
            # Ensure we have a list
            if not isinstance(current, list):
                return  # Can't create array in non-array context
            # Extend list if needed
            while len(current) <= segment:
                current.append({})
            current = current[segment]
        else:
            # Ensure we have a dict
            if segment not in current:
                # Peek ahead to see if next segment is an array index
                next_idx = segments.index(segment) + 1
                if next_idx < len(segments) and isinstance(segments[next_idx], int):
                    current[segment] = []
                else:
                    current[segment] = {}
            current = current[segment]
    
    # Set final value
    final_segment = segments[-1]
    if isinstance(final_segment, int):
        if isinstance(current, list):
            while len(current) <= final_segment:
                current.append({})
            current[final_segment] = value
    else:
        if isinstance(current, dict):
            current[final_segment] = value


def _parse_path(path: str) -> List[Any]:
    """
    Parse a path string into segments.
    
    Examples:
        'id' -> ['id']
        'ports[0].pin_count' -> ['ports', 0, 'pin_count']
    
    Args:
        path: Path string
    
    Returns:
        List of segments (strings for keys, ints for indices)
    """
    segments = []
    current = ""
    in_bracket = False
    
    for char in path:
        if char == "[":
            if current:
                segments.append(current)
                current = ""
            in_bracket = True
        elif char == "]":
            if in_bracket and current:
                segments.append(int(current))
                current = ""
            in_bracket = False
        elif char == "." and not in_bracket:
            if current:
                segments.append(current)
                current = ""
        else:
            current += char
    
    if current:
        segments.append(current)
    
    return segments


def _format_value_for_excel(value: Any, field_type: Optional[str]) -> Any:
    """
    Format a Python value for Excel export.
    
    Args:
        value: Python value
        field_type: Expected type ('string', 'integer', 'boolean', etc.)
    
    Returns:
        Excel-compatible value
    """
    if value is None:
        return ""
    
    if field_type == "boolean":
        return "TRUE" if value else "FALSE"
    elif field_type == "integer":
        return int(value) if value != "" else ""
    elif field_type == "string":
        if isinstance(value, list):
            return ", ".join(str(v) for v in value)
        return str(value)
    else:
        return value


def _parse_value_from_excel(value: Any, field_type: Optional[str]) -> Any:
    """
    Parse an Excel cell value into Python type.
    
    Args:
        value: Excel cell value
        field_type: Expected type ('string', 'integer', 'boolean', etc.)
    
    Returns:
        Parsed Python value
    """
    if value in (None, ""):
        if field_type == "integer":
            return 0  # Blank integers default to 0 for safety
        return None
    
    if field_type == "boolean":
        if isinstance(value, bool):
            return value
        return str(value).upper() in ("TRUE", "YES", "1")
    elif field_type == "integer":
        try:
            return int(value)
        except (ValueError, TypeError):
            return 0
    elif field_type == "string":
        return str(value)
    else:
        return value
