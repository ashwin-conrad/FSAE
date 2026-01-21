# Filename Conventions

## Overview

RaceCarWiringTool uses a JSON-first architecture where each entity (device type, connector type, device instance, net, view) is stored as a separate JSON file. This document describes the mapping between entity IDs and filesystem paths.

## ID-to-Filename Mapping

### Colon Sanitization

Windows filesystems interpret colons (`:`) as drive letter separators (e.g., `C:`), which causes `FileNotFoundError` when used in filenames. To work around this limitation, the system automatically sanitizes IDs when creating filenames:

**Rule:** Replace all colons (`:`) with underscores (`_`) in filenames

**Examples:**
- `D:BAT1` → `D_BAT1.json`
- `C:DT_06` → `C_DT_06.json`
- `W:PWR_001` → `W_PWR_001.json`

### Implementation

The sanitization is implemented in [`BaseJsonRepository._object_path()`](../src/racecar_wiring_tool/data_access/_base_repo.py):

```python
def _object_path(self, object_type: str, object_id: str) -> Path:
    """Get the filesystem path for a JSON object."""
    safe_id = object_id.replace(":", "_")
    return self._object_dir(object_type) / f"{safe_id}.json"
```

### ID Preservation

**Critical:** The actual ID stored in the JSON file must preserve the original colon format. Only the filename is sanitized.

When listing entities, the system reads the `id` field from the JSON content rather than parsing filenames:

```python
def list(self, object_type: str) -> Dict[str, JsonDict]:
    """List all objects of a given type."""
    for path in sorted(directory.glob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            data: JsonDict = json.load(f)
        object_id = self._extract_id(data)  # Read from JSON, not filename
        result[object_id] = data
    return result
```

## Entity-Specific Examples

### Device Types
- **Library Location:** `library/data/device_types/`
- **ID Format:** `D:<TYPE_NAME>` (e.g., `D:ECU`, `D:Sensor_TPS`)
- **Filename:** `D_<TYPE_NAME>.json` (e.g., `D_ECU.json`, `D_Sensor_TPS.json`)

### Connector Types
- **Library Location:** `library/data/connector_types/`
- **ID Format:** `C:<CONNECTOR_NAME>` (e.g., `C:DT_06`, `C:AMPSEAL_35`)
- **Filename:** `C_<CONNECTOR_NAME>.json` (e.g., `C_DT_06.json`, `C_AMPSEAL_35.json`)

### Device Instances
- **Project Location:** `projects/<PROJECT_NAME>/device_instances/`
- **ID Format:** `D:<INSTANCE_NAME>` (e.g., `D:BAT1`, `D:ECU_MAIN`)
- **Filename:** `D_<INSTANCE_NAME>.json` (e.g., `D_BAT1.json`, `D_ECU_MAIN.json`)

### Nets
- **Project Location:** `projects/<PROJECT_NAME>/nets/`
- **ID Format:** `W:<NET_NAME>` (e.g., `W:PWR_12V`, `W:CAN_H`)
- **Filename:** `W_<NET_NAME>.json` (e.g., `W_PWR_12V.json`, `W_CAN_H.json`)

### Views
- **Project Location:** `projects/<PROJECT_NAME>/views/`
- **ID Format:** `VIEW:<VIEW_NAME>` (e.g., `VIEW:harness-overview`)
- **Filename:** `VIEW_<VIEW_NAME>.json` (e.g., `VIEW_harness-overview.json`)

## Migration Notes

### Pre-Windows-Fix Behavior

Prior to the Windows path fix, the system attempted to use colons directly in filenames, causing failures on Windows:

```python
# OLD (BROKEN ON WINDOWS):
def _object_path(self, object_type: str, object_id: str) -> Path:
    return self._object_dir(object_type) / f"{object_id}.json"
# Result: D:BAT1.json → FileNotFoundError on Windows
```

### Post-Windows-Fix Behavior

After the fix, filenames use underscores while preserving IDs in JSON:

```python
# NEW (CROSS-PLATFORM):
def _object_path(self, object_type: str, object_id: str) -> Path:
    safe_id = object_id.replace(":", "_")
    return self._object_dir(object_type) / f"{safe_id}.json"
# Result: D_BAT1.json → Works on Windows
```

## Validation

The system validates that:
1. Filenames match the expected pattern: `<PREFIX>_<NAME>.json`
2. JSON content contains an `id` field matching the ID prefix convention
3. The `id` field uses the original colon format (e.g., `D:BAT1`, not `D_BAT1`)

Schema validation enforces ID format requirements via regex patterns:

```json
{
  "id": {
    "type": "string",
    "pattern": "^D:[a-zA-Z0-9_-]+$"
  }
}
```

## Best Practices

1. **Always use the repository API** to save/load entities - never manipulate JSON files directly
2. **IDs must use colons** as separators (e.g., `D:BAT1`, not `D_BAT1`)
3. **Filenames will automatically use underscores** - don't manually rename files
4. **Don't parse IDs from filenames** - always read the `id` field from JSON content
5. **Case sensitivity:** IDs are case-sensitive; use consistent casing (e.g., `D:BAT1` not `d:bat1`)

## Cross-Platform Compatibility

The colon-to-underscore mapping ensures compatibility across:
- **Windows:** Colons reserved for drive letters (C:, D:, etc.)
- **macOS/Linux:** Colons allowed but sanitized for consistency
- **Git:** All platforms use the same filename format in version control

## Related Documentation

- [Data Access Layer](modules.md#data-access-layer)
- [CLI Reference](cli.md)
- [Troubleshooting: Windows Path Issues](troubleshooting.md#windows-path-issues)
