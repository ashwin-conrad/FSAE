from openpyxl import load_workbook
from pathlib import Path

wb_path = Path('src/racecar_wiring_tool/library/data/library.xlsx')
wb = load_workbook(wb_path, data_only=True)

print(f"Sheets in workbook: {wb.sheetnames}")

if 'DeviceTypes' in wb.sheetnames:
    ws = wb['DeviceTypes']
    rows = list(ws.iter_rows(values_only=True))
    
    print(f"\nTotal rows in DeviceTypes: {len(rows)}")
    
    if rows:
        print(f"\nHeader row: {rows[0]}")
        
        print(f"\nData rows:")
        for i, row in enumerate(rows[1:], 1):
            # Get first 5 columns: id, label, device_class, subclass, safety_critical
            id_val = row[0] if len(row) > 0 else None
            label_val = row[1] if len(row) > 1 else None
            class_val = row[2] if len(row) > 2 else None
            port_count_idx = 7  # Based on schema: id, label, device_class, subclass, safety_critical, description, tags, port_count
            port_count = row[port_count_idx] if len(row) > port_count_idx else None
            
            print(f"  Row {i}: id='{id_val}', label='{label_val}', class='{class_val}', port_count={port_count}")
            
            if i >= 10:  # Only show first 10 data rows
                break
else:
    print("DeviceTypes sheet not found!")
