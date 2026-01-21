# Troubleshooting Guide

Common errors and solutions for RaceCarWiringTool.

---

## Schema Validation Errors

### Error: 'field_name' is a required property

**Cause:** JSON file is missing a required field.

**Example:**
```
Error: device_instances/ecu1.json: 'device_type_id' is a required property
```

**Solution:**
1. Open the affected JSON file
2. Add the missing required field
3. Check schema documentation in [inputs.md](inputs.md) for required fields

**For device_instance.schema.json:**
- Required fields: `id`, `label`, `device_type_id`

**For net.schema.json:**
- Required fields: `id`, `label`, `connections`

---

### Error: Additional properties are not allowed

**Cause:** JSON file contains fields not defined in the schema.

**Example:**
```
Error: nets/can-h.json: Additional properties are not allowed ('invalid_field' was unexpected)
```

**Solution:**
1. Open the affected JSON file
2. Remove the extra field or rename it to match schema
3. Validate against schema in [inputs.md](inputs.md)

**Common typos:**
- `devce_type_id` → `device_type_id`
- `lable` → `label`
- `conections` → `connections`

---

### Error: 'value' is not one of [...]

**Cause:** Field value doesn't match allowed enum values.

**Example:**
```
Error: library/device_types/sensor-temp.json: 'power' is not one of ['controller', 'sensor', 'actuator']
```

**Solution:**
1. Check valid enum values in [inputs.md#enums](inputs.md#enums)
2. Update JSON file with correct enum value
3. Valid values are case-sensitive

**Common enum fields:**
- `device_class`: controller, sensor, actuator, power-distribution, connector
- `safety_critical`: asil-a, asil-b, asil-c, asil-d, qm
- `signal_role`: power, ground, signal, can-h, can-l, sensor-input, pwm-output
- `voltage_domain`: 12v, 5v, 3v3, ground, can-h, can-l

---

### Error: 'value' is not of type 'string'

**Cause:** Field has wrong data type.

**Example:**
```
Error: device_instances/ecu1.json: 123 is not of type 'string'
```

**Solution:**
1. Check expected data type in schema
2. Wrap numbers in quotes if field expects string: `123` → `"123"`
3. Remove quotes if field expects number: `"100"` → `100`

**Common type errors:**
- `"id": 123` → `"id": "123"` (IDs are strings)
- `"x": "100"` → `"x": 100` (coordinates are numbers)
- `"pin_count": "4"` → `"pin_count": 4` (counts are numbers)

---

### Error: Referenced object 'id' not found

**Cause:** JSON file references an entity that doesn't exist.

**Example:**
```
Error: device_instances/ecu1.json: device_type_id 'ecu-primary' not found in library
```

**Solution:**
1. Verify the referenced ID exists:
   - For `device_type_id`: Check `library/data/device_types/<id>.json` exists
   - For `connector_type_id`: Check `library/data/connector_types/<id>.json` exists
2. Fix typo in reference ID
3. Create the missing library entity if needed

**Tip:** Use `racecar-wiring export-library library.xlsx` to see all available library IDs

---

## Excel Import Errors

### Error: import-excel is destructive; re-run with --apply

**Cause:** Missing required `--apply` flag for destructive operation.

**Solution:**
```bash
# Wrong:
racecar-wiring import-excel device-types library.xlsx

# Correct:
racecar-wiring import-excel device-types library.xlsx --apply
```

All import operations require `--apply` flag to prevent accidental data loss.

---

### Error: Unknown Excel domain

**Cause:** Invalid domain name provided.

**Example:**
```bash
racecar-wiring export-excel devices output.xlsx
# Error: Unknown Excel domain 'devices'. Expected one of: device-types, device-instances, netlist
```

**Solution:**
Use correct domain name:
- `device-types` (not devices, device_types)
- `device-instances` (not instances, device_instances)
- `netlist` (not nets, netlists)

**Domain aliases:**
- `device-type`, `device_types`, `device_type` → `device-types`
- `device-instance`, `device_instances`, `device_instance` → `device-instances`
- `net`, `nets` → `netlist`

---

### Error: Column 'column_name' not found in Excel sheet

**Cause:** Excel workbook is missing required column or has typo.

**Solution:**
1. Re-export a fresh template: `racecar-wiring export-excel <domain> template.xlsx`
2. Copy data from old workbook to new template
3. Ensure column names match exactly (case-sensitive)

**Required columns for device-types:**
- id, label, device_class

**Required columns for device-instances:**
- id, label, device_type_id

**Required columns for netlist:**
- id, label, connections

---

### Error: Invalid value in row N

**Cause:** Data validation failed for a specific row.

**Solution:**
1. Check row N in Excel workbook
2. Verify all required fields are filled
3. Check enum values match allowed values (use dropdowns if available)
4. Check data types (numbers vs strings)

**Common issues:**
- Empty required field
- Invalid enum value (typo or wrong case)
- Number in string field or vice versa

---

## File System Errors

### Error: FileNotFoundError: [Errno 2] No such file or directory

**Cause:** File or directory doesn't exist.

**Solution:**
1. **Check file path:** Verify path is correct and file exists
2. **Check working directory:** Run commands from project root
3. **Use absolute paths:** Provide full path to avoid ambiguity
4. **Create directory:** Use `racecar-wiring init <project>` to create project structure

**Example:**
```bash
# Error: library/device_types/ecu1.json not found
# Solution: Wrong directory - device instances are in projects/<name>/device_instances/
racecar-wiring export-excel device-instances --project-root ./projects/UA-28 output.xlsx
```

---

### Error: PermissionError: [Errno 13] Permission denied

**Cause:** File is open in another program or insufficient permissions.

**Solution:**
1. **Close Excel:** If file is open in Excel, close it before importing
2. **Close editors:** Close any text editors with JSON files open
3. **Check file permissions:** Ensure you have write access to directory
4. **Run as administrator:** If needed (Windows)

---

### Error: FileExistsError: Device type 'id' already exists

**Cause:** Attempting to create entity with duplicate ID.

**Solution:**
1. **Update instead of create:** Use `update_device_type()` instead of `create_device_type()`
2. **Choose different ID:** Use unique ID for new entity
3. **Delete existing:** Remove existing entity first (if intentional)

**API usage:**
```python
# Wrong:
repo.create_device_type({"id": "ecu-primary", ...})  # Fails if exists

# Correct:
repo.update_device_type({"id": "ecu-primary", ...})  # Updates existing
```

---

## Draw.io Errors

### Error: View 'view-id' not found

**Cause:** View JSON file doesn't exist.

**Solution:**
1. **List available views:** `ls projects/<project>/views/`
2. **Use correct view ID:** Check exact filename (without .json extension)
3. **Generate view first:** Use `racecar-wiring generate-view <project> --type <type>`

**Example:**
```bash
# Error: View 'harness' not found
# Correct view ID:
racecar-wiring export-drawio --view harness-overview-01 --project-root ./projects/UA-28 diagram.drawio
```

---

### Error: import-drawio is destructive; re-run with --apply

**Cause:** Missing required `--apply` flag.

**Solution:**
```bash
# Correct:
racecar-wiring import-drawio --view VIEW_ID diagram.drawio --apply
```

---

### Error: Structural changes detected; use --allow-structural-changes

**Cause:** Draw.io diagram has different nodes/edges than view JSON.

**Solution:**

**Option 1: Layout-only update (recommended)**
```bash
# Import only position changes
racecar-wiring import-drawio --view VIEW_ID diagram.drawio --apply
```

**Option 2: Allow structural changes**
```bash
# Import position AND structural changes (add/remove nodes/edges)
racecar-wiring import-drawio --view VIEW_ID diagram.drawio --apply --allow-structural-changes
```

**Default behavior:** Layout-only (safer, preserves data integrity)

---

## CLI Errors

### Error: error: the following arguments are required

**Cause:** Missing required CLI argument.

**Example:**
```bash
racecar-wiring export-drawio output.drawio
# Error: the following arguments are required: --view
```

**Solution:**
Add required argument:
```bash
racecar-wiring export-drawio --view VIEW_ID output.drawio
```

---

### Error: Command not found: racecar-wiring

**Cause:** Package not installed or not in PATH.

**Solution:**
```bash
# Install package
pip install -e .

# Verify installation
racecar-wiring --help

# Alternative: Use python module
python -m racecar_wiring_tool.tools.cli --help
```

---

## Validation Workflow Errors

### Error: Snapshot 'tag' already exists

**Cause:** Attempting to create snapshot with existing tag name.

**Solution:**

**Option 1: Use different tag**
```bash
racecar-wiring snapshot --tag v1.1-baseline
```

**Option 2: Overwrite existing**
```bash
racecar-wiring snapshot --tag v1.0-baseline --overwrite
```

---

## JSON Structure Errors

### Malformed JSON

**Symptoms:**
- `JSONDecodeError: Expecting ',' delimiter`
- `JSONDecodeError: Expecting property name enclosed in double quotes`

**Common causes:**
1. **Trailing comma:** `{"id": "ecu1",}` → `{"id": "ecu1"}`
2. **Missing comma:** `{"id": "ecu1" "label": "ECU"}` → `{"id": "ecu1", "label": "ECU"}`
3. **Single quotes:** `{'id': 'ecu1'}` → `{"id": "ecu1"}`
4. **Unquoted keys:** `{id: "ecu1"}` → `{"id": "ecu1"}`

**Solution:**
1. Use JSON validator (online or IDE)
2. Check for common syntax errors
3. Re-export from Excel if hand-editing is error-prone

---

### Circular References

**Error:**
```
Error: Circular reference detected: A references B, B references A
```

**Solution:**
1. Review reference chain
2. Remove circular dependency
3. Restructure data model if needed

**Example:**
- Device instance references device type (OK)
- Device type cannot reference specific device instance (circular)

---

## Getting More Help

### Enable Debug Logging

Add logging to see detailed error messages:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Run Validation

Check all data for errors:

```bash
# Strict mode (exit on error)
racecar-wiring validate --mode strict

# Warn mode (log only)
racecar-wiring validate --mode warn
```

### Check Schema Documentation

See [inputs.md](inputs.md) for complete schema documentation.

### Common Debugging Steps

1. **Validate data:** `racecar-wiring validate --mode strict`
2. **Check file exists:** Verify file paths are correct
3. **Check references:** Ensure all referenced IDs exist
4. **Re-export template:** Generate fresh Excel template
5. **Check permissions:** Close files in other programs

---

## See Also

- [CLI Reference](cli.md) - All CLI commands
- [Input Formats](inputs.md) - JSON schemas and validation rules
- [Output Formats](outputs.md) - Excel and Draw.io structures
- [Overview](../overview/index.md) - Workflows and examples
