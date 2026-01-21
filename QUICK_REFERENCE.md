# Quick Reference: Schema-Driven Excel Library Workflow

## New ID Format Cheat Sheet

```
Device Type:     D_ECU_PRIMARY
Port:            P_ECU_PRIMARY_1
Pin:             X_ECU_PRIMARY_1_2
Connector:       C_DT04_4P
Device Instance: D_ECU1
Net:             W_CAN_H
View:            VIEW_HARNESS_OVERVIEW_01
```

## DeviceTypes Sheet Columns (Schema-Driven)

### Base Columns
- `id` - Device type ID (e.g., `D_ECU_PRIMARY`)
- `label` - Human-readable name
- `device_class` - Dropdown: ECU, SENSOR, ACTUATOR, etc.
- `subclass` - Optional subcategory
- `safety_critical` - Dropdown: SAFETY_CRITICAL, NON_CRITICAL, etc.
- `description` - Long description
- `tags` - Comma-separated tags
- `port_count` - Number of ports (1-20)

### Repeater Columns (Always 20 Columns)
- `Pins in port 1` - Pin count for port 1 (blank = 0)
- `Pins in port 2` - Pin count for port 2
- ...
- `Pins in port 20` - Pin count for port 20

### Dynamic Columns
- `prop:*` - Custom properties (e.g., `prop:voltage`, `prop:max_current`)
- `ext:*` - Extensions (e.g., `ext:supplier_part_number`)

## One-Stop Workflow (DeviceTypes Sheet Only)

### Step 1: Export Template
```bash
racecar-wiring sync-main-library
# Choose: 1) JSON → Excel
```

### Step 2: Edit in Excel

**Example: 3-port sensor with varying pin counts**

| id | label | device_class | port_count | Pins in port 1 | Pins in port 2 | Pins in port 3 | Pins in port 4... |
|----|-------|--------------|------------|----------------|----------------|----------------|-------------------|
| D_TEMP_SENSOR | Temperature Sensor | SENSOR | 3 | 2 | 3 | 1 | |

**Result after import:**
- Port 1: 2 pins (`X_TEMP_SENSOR_1_1`, `X_TEMP_SENSOR_1_2`)
- Port 2: 3 pins (`X_TEMP_SENSOR_2_1`, `X_TEMP_SENSOR_2_2`, `X_TEMP_SENSOR_2_3`)
- Port 3: 1 pin (`X_TEMP_SENSOR_3_1`)

### Step 3: Import Changes
```bash
racecar-wiring sync-main-library
# Choose: 2) Excel → JSON
# Confirm: yes
```

### Step 4: Verify
```bash
racecar-wiring validate --mode strict
```

## Advanced Workflow (Ports/Pins Sheets)

### When to Use
- Need to specify connector types per port
- Need to set pin-level electrical metadata
- Need custom port labels

### Step 1: Export After Initial DeviceTypes Import
```bash
racecar-wiring sync-main-library
# Choose: 1) JSON → Excel
# Ports/Pins sheets now populated
```

### Step 2: Edit Ports Sheet

| device_type_id | port_id | label | connector_type_id | direction | gender |
|----------------|---------|-------|-------------------|-----------|--------|
| D_ECU_PRIMARY | P_ECU_PRIMARY_1 | Power | C_DT04_4P | power | female |
| D_ECU_PRIMARY | P_ECU_PRIMARY_2 | CAN Bus | C_DT06_2P | inout | male |

### Step 3: Edit Pins Sheet

| device_type_id | port_id | pin_id | index | label | signal_role | electrical_class |
|----------------|---------|--------|-------|-------|-------------|------------------|
| D_ECU_PRIMARY | P_ECU_PRIMARY_1 | X_ECU_PRIMARY_1_1 | 1 | 12V | POWER | POWER_SUPPLY |
| D_ECU_PRIMARY | P_ECU_PRIMARY_1 | X_ECU_PRIMARY_1_2 | 2 | GND | GROUND | GROUND |

### Step 4: Import (Additive Merge)
```bash
racecar-wiring sync-main-library
# Choose: 2) Excel → JSON
# Existing ports/pins preserved
# New metadata merged in
```

## Sync Commands Quick Reference

### Main Library Sync
```bash
racecar-wiring sync-main-library
```
- Defaults to: `<library_root>/library.xlsx`
- Prompts for direction (JSON↔Excel)
- Interactive and safe

### Project Library Sync
```bash
racecar-wiring sync-project-library
```
- Lists available projects
- Prompts for selection
- Defaults to: `<project>/library/library.xlsx`
- Prompts for direction

### Manual Commands (For Scripts)
```bash
# Export main library
racecar-wiring export-library library.xlsx

# Import main library
racecar-wiring import-library library.xlsx --apply

# Export project library
racecar-wiring export-library --project UA-27 library.xlsx

# Import project library
racecar-wiring import-library --project UA-27 library.xlsx --apply
```

## Additive Merge Behavior

### Reducing Port Count
❌ **Old Behavior:** Error, refuse to proceed  
✅ **New Behavior:** Warning, preserve existing ports

**Example:**
```
Excel: port_count = 2
JSON:  3 ports exist

Result: Keep all 3 ports, log warning
```

### Reducing Pin Count
❌ **Old Behavior:** Error, refuse to proceed  
✅ **New Behavior:** Warning, preserve existing pins

**Example:**
```
Excel: Pins in port 1 = 4
JSON:  Port 1 has 6 pins

Result: Keep all 6 pins, log warning
```

### Manual Deletion Required
If you intentionally want fewer ports/pins:
1. Export to Excel
2. Edit JSON directly to remove unwanted ports/pins
3. Re-export to get updated Excel template

## Common Patterns

### Simple Device (Single Connector)
```
port_count = 1
Pins in port 1 = 8
```
Result: 1 port with 8 pins

### Multi-Port Device (Different Connectors)
```
port_count = 3
Pins in port 1 = 12  (Power connector)
Pins in port 2 = 2   (CAN bus)
Pins in port 3 = 4   (Sensor inputs)
```
Result: 3 ports with 12, 2, and 4 pins respectively

### Variable Configuration (Use Advanced Workflow)
1. Set base in DeviceTypes: `port_count = 3`, all pins = 0
2. Edit Ports sheet: Add connector types
3. Edit Pins sheet: Define signals individually

## Troubleshooting

### Warning: "Device requests N ports but M exist"
**Cause:** Excel has fewer ports than JSON  
**Action:** Intentional? Manually edit JSON. Mistake? Fix Excel.

### Warning: "Port has N pins but sheet requests M"
**Cause:** Excel has fewer pins than JSON  
**Action:** Intentional? Manually edit JSON. Mistake? Fix Excel.

### Deprecation Warning: "pins_per_port column ignored"
**Cause:** Old Excel template with legacy column  
**Action:** Remove `pins_per_port` column, use `Pins in port N` columns

### Validation Error: "ID pattern mismatch"
**Cause:** Using old colon-based IDs (`D:ECU` instead of `D_ECU`)  
**Action:** Update IDs to underscore format

### File Not Found: library.xlsx
**Cause:** First time using sync command  
**Action:** Choose "1) JSON → Excel" first to create template

## Best Practices

1. **Always use sync commands** for interactive workflows
2. **Export first** when unsure - it's non-destructive
3. **Validate after import** to catch issues early
4. **Use DeviceTypes sheet** for initial setup
5. **Use Ports/Pins sheets** for fine-tuning
6. **Never manually delete** ports/pins from JSON - use Excel
7. **Keep backups** before major imports
8. **Test round-trip** on sample data first

## Enums Reference

The Enums sheet (hidden) contains dropdown values for:
- `device_class` - ECU, SENSOR, ACTUATOR, DISPLAY, etc.
- `subclass` - Varies by device_class
- `safety_critical` - SAFETY_CRITICAL, NON_CRITICAL, etc.
- `signal_role` - POWER, GROUND, CAN_H, CAN_L, DIGITAL, ANALOG, etc.
- `electrical_class` - POWER_SUPPLY, GROUND, DIGITAL_SINGLE_ENDED, etc.
- `voltage_domain` - 12V, 5V, 3V3, GND, etc.

Auto-refreshed on every export to match current JSON enum definitions.
