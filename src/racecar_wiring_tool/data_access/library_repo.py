from __future__ import annotations

from pathlib import Path
import json
from typing import Any, Dict, List

from jsonschema import Draft7Validator

from ._base_repo import BaseJsonRepository
from ._base_repo import JsonDict
from ..config.paths import (
    default_library_data_dir,
    default_library_enums_dir,
    default_library_root,
    default_library_schema_dir,
)


class LibraryRepository(BaseJsonRepository):
    """
    Repository for library-level reference data (device types, pin types, etc.).

    The default root and schema directories are resolved from config/paths.json.
    """

    def __init__(
        self,
        root_dir: Path | str | None = None,
        schema_dir: Path | str | None = None,
        *,
        enums_dir: Path | str | None = None,
        validate_on_load: bool = True,
        validate_on_save: bool = True,
        validate_enum_schema: bool = True,
    ) -> None:
        base_root = default_library_data_dir()  # Changed from default_library_root() to use data subdirectory
        base_schema = default_library_schema_dir()
        base_enums = default_library_enums_dir()

        super().__init__(
            root_dir=Path(root_dir) if root_dir is not None else base_root,
            schema_dir=Path(schema_dir) if schema_dir is not None else base_schema,
            validate_on_load=validate_on_load,
            validate_on_save=validate_on_save,
        )
        self.enums_dir = Path(enums_dir) if enums_dir is not None else base_enums
        self.validate_enum_schema = validate_enum_schema

    # ---- Device type CRUD ------------------------------------------
    def get_device_type(self, device_type_id: str) -> JsonDict:
        """Return a device type by id."""
        return self.get("device_type", device_type_id)

    def list_device_types(self) -> Dict[str, JsonDict]:
        """Return all device types keyed by id."""
        return self.list("device_type")

    def create_device_type(self, obj: JsonDict) -> Path:
        """
        Create a new device type (append-only behavior).

        Raises FileExistsError if the id already exists.
        """
        object_id = self._extract_id(obj)
        path = self._object_path("device_type", object_id)
        if path.exists():
            raise FileExistsError(f"Device type '{object_id}' already exists")
        return self.save("device_type", obj)

    def update_device_type(self, obj: JsonDict) -> Path:
        """
        Update an existing device type.

        Raises FileNotFoundError if the id does not exist.
        """
        object_id = self._extract_id(obj)
        path = self._object_path("device_type", object_id)
        if not path.exists():
            raise FileNotFoundError(f"Device type '{object_id}' does not exist")
        return self.save("device_type", obj)

    def delete_device_type(self, device_type_id: str) -> None:
        """Device types are append-only; deletion is not allowed."""
        raise NotImplementedError("Device types are append-only and cannot be deleted")

    # ---- Enum CRUD --------------------------------------------------
    def list_enums(self) -> List[str]:
        """Return the available enum names (file stems)."""
        if not self.enums_dir.exists():
            return []
        return sorted(path.stem for path in self.enums_dir.glob("*.json"))

    def get_enum(self, name: str) -> JsonDict:
        """Load an enum JSON file by name (without extension)."""
        path = self._enum_path(name)
        with path.open("r", encoding="utf-8") as f:
            data: JsonDict = json.load(f)
        if self.validate_enum_schema:
            self._validate_enum_schema(data)
        return data

    def save_enum(self, name: str, payload: JsonDict) -> Path:
        """Save an enum JSON file deterministically."""
        if self.validate_enum_schema:
            self._validate_enum_schema(payload)
        path = self._enum_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, sort_keys=True, separators=(",", ":"))
        tmp_path.replace(path)
        return path

    # ---- Internals --------------------------------------------------
    def _enum_path(self, name: str) -> Path:
        if not name:
            raise ValueError("Enum name is required")
        filename = name if name.endswith(".json") else f"{name}.json"
        return self.enums_dir / filename

    @staticmethod
    def _validate_enum_schema(payload: Dict[str, Any]) -> None:
        """Ensure enum payloads are valid Draft 7 schemas."""
        Draft7Validator.check_schema(payload)
