from pathlib import Path
from src.racecar_wiring_tool.tools.excel.import_library import import_library_workbook

library_root = Path('src/racecar_wiring_tool/library/data')
workbook_path = Path('src/racecar_wiring_tool/library/data/library.xlsx')

print(f"Importing from: {workbook_path}")
print(f"Library root: {library_root}")

import_library_workbook(library_root, workbook_path)

print("\nChecking what was saved...")
from src.racecar_wiring_tool.data_access.library_repo import LibraryRepository

repo = LibraryRepository(root_dir=library_root, validate_on_load=False)
device_types = repo.list('device_type')

print(f"\nDevice types in library after import:")
for dt_id in sorted(device_types.keys()):
    dt = device_types[dt_id]
    print(f"  {dt_id}: {dt.get('label')} - {len(dt.get('ports', []))} ports")
