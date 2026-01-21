from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

from jsonschema import Draft7Validator, RefResolver, ValidationError


SchemaMap = Dict[str, Draft7Validator]
JsonDict = Dict[str, Any]


@dataclass
class BaseJsonRepository:
    """
    Minimal JSON repository.

    Responsibilities:
    - Map object types to JSON files on disk.
    - Load/save JSON deterministically (sorted keys, UTF-8, LF).
    - Optionally validate payloads with jsonschema.
    - Provide a simple in-memory cache keyed by (type, id).
    """

    root_dir: Path
    schema_dir: Path
    validate_on_load: bool = True
    validate_on_save: bool = True

    _schemas: SchemaMap = field(default_factory=dict, init=False)
    _cache: Dict[tuple, JsonDict] = field(default_factory=dict, init=False)
    _schema_store: Dict[str, Any] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self.root_dir = Path(self.root_dir)
        self.schema_dir = Path(self.schema_dir)

    # ---- Public API -------------------------------------------------
    def get(self, object_type: str, object_id: str) -> JsonDict:
        key = (object_type, object_id)
        if key in self._cache:
            return self._cache[key]

        path = self._object_path(object_type, object_id)
        with path.open("r", encoding="utf-8") as f:
            data: JsonDict = json.load(f)

        if self.validate_on_load:
            self._validate(object_type, data)

        self._cache[key] = data
        return data

    def list(self, object_type: str) -> Dict[str, JsonDict]:
        directory = self._object_dir(object_type)
        result: Dict[str, JsonDict] = {}

        if not directory.exists():
            return result

        for path in sorted(directory.glob("*.json")):
            # Read the JSON to get the actual ID (handles filename sanitization)
            with path.open("r", encoding="utf-8") as f:
                data: JsonDict = json.load(f)
            object_id = self._extract_id(data)
            
            if self.validate_on_load:
                self._validate(object_type, data)
            
            key = (object_type, object_id)
            self._cache[key] = data
            result[object_id] = data

        return result

    def save(self, object_type: str, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        if self.validate_on_save:
            self._validate(object_type, obj)

        path = self._object_path(object_type, object_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Pretty-printed JSON output with 2-space indentation
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, indent=2, sort_keys=True)
        tmp_path.replace(path)

        self._cache[(object_type, object_id)] = obj
        return path

    # ---- Internals --------------------------------------------------
    def _object_dir(self, object_type: str) -> Path:
        """
        Return the directory where instances of `object_type` are stored.

        Default convention: <root>/<object_type>s
        e.g. device_type -> <root>/device_types
        """
        if object_type.endswith("s"):
            name = object_type
        else:
            name = f"{object_type}s"
        return self.root_dir / name

    def _object_path(self, object_type: str, object_id: str) -> Path:
        """
        Return the path for a single object JSON file.
        
        With underscore-based IDs (D_ECU, P_ECU_1), no sanitization needed.
        """
        return self._object_dir(object_type) / f"{object_id}.json"

    def _schema_path(self, object_type: str) -> Optional[Path]:
        """
        Map an object_type to a schema file in schema_dir.

        Default convention: <schema_dir>/<object_type>.schema.json
        """
        candidate = self.schema_dir / f"{object_type}.schema.json"
        return candidate if candidate.exists() else None

    def _get_validator(self, object_type: str) -> Optional[Draft7Validator]:
        if object_type in self._schemas:
            return self._schemas[object_type]

        schema_path = self._schema_path(object_type)
        if schema_path is None:
            return None

        with schema_path.open("r", encoding="utf-8") as f:
            schema = json.load(f)

        schema_uri = schema_path.resolve().as_uri()
        resolver = RefResolver(
            base_uri=schema_uri,
            referrer=schema,
            store=self._build_schema_store(),
        )
        validator = Draft7Validator(schema=schema, resolver=resolver)
        self._schemas[object_type] = validator
        return validator

    def _build_schema_store(self) -> Dict[str, Any]:
        if self._schema_store:
            return self._schema_store
        if not self.schema_dir.exists():
            return self._schema_store
        for schema_path in sorted(self.schema_dir.glob("*.schema.json")):
            with schema_path.open("r", encoding="utf-8") as f:
                schema = json.load(f)
            schema_uri = schema_path.resolve().as_uri()
            self._schema_store[schema_uri] = schema
            schema_id = schema.get("$id")
            if isinstance(schema_id, str) and schema_id:
                self._schema_store[schema_id] = schema
        return self._schema_store

    def _validate(self, object_type: str, obj: JsonDict) -> None:
        validator = self._get_validator(object_type)
        if validator is None:
            return
        errors = sorted(validator.iter_errors(obj), key=lambda e: e.path)
        if errors:
            # Raise the first error for simplicity; callers can catch ValidationError.
            raise errors[0]

    @staticmethod
    def _extract_id(obj: JsonDict) -> str:
        object_id = obj.get("id")
        if not isinstance(object_id, str) or not object_id:
            raise ValueError("Object is missing required string 'id' field")
        return object_id
