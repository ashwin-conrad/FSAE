from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List

from jsonschema import Draft7Validator, RefResolver


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ValidationIssue:
    path: Path
    object_type: str
    message: str
    schema_path: Path | None = None
    instance_path: str | None = None

    def format(self) -> str:
        location = self.instance_path or "$"
        schema_hint = f" (schema: {self.schema_path})" if self.schema_path else ""
        return f"{self.path} [{self.object_type}] {location}: {self.message}{schema_hint}"


@dataclass
class SchemaEnforcer:
    library_root: Path
    project_root: Path
    library_schema_dir: Path | None = None
    project_schema_dir: Path | None = None

    _validators: Dict[Path, Draft7Validator] = field(default_factory=dict, init=False)
    _schema_stores: Dict[Path, Dict[str, Any]] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self.library_root = Path(self.library_root)
        self.project_root = Path(self.project_root)
        if self.library_schema_dir is None:
            self.library_schema_dir = self.library_root / "schemas"
        if self.project_schema_dir is None:
            self.project_schema_dir = self.project_root / "schemas"

    def validate_all(self, *, mode: str = "strict", validate_references: bool = False) -> int:
        if mode not in {"strict", "warn"}:
            raise ValueError("mode must be 'strict' or 'warn'")

        issues: List[ValidationIssue] = []
        issues.extend(
            self._validate_root(
                root_dir=self.library_root,
                schema_dir=self.library_schema_dir,
            )
        )
        issues.extend(
            self._validate_root(
                root_dir=self.project_root,
                schema_dir=self.project_schema_dir,
            )
        )
        
        # Add referential integrity checks
        if validate_references:
            issues.extend(self._validate_references())

        if issues:
            log_level = logging.ERROR if mode == "strict" else logging.WARNING
            for issue in issues:
                logger.log(log_level, issue.format())
            logger.log(
                log_level,
                "Validation completed with %s issue(s).",
                len(issues),
            )
        else:
            logger.info("Validation succeeded with no issues.")

        return len(issues)

    def _validate_root(self, *, root_dir: Path, schema_dir: Path | None) -> List[ValidationIssue]:
        if schema_dir is None or not schema_dir.exists():
            logger.warning("Schema directory missing: %s", schema_dir)
            return []

        schema_map = self._schema_map(schema_dir)
        issues: List[ValidationIssue] = []
        for object_type, schema_path in schema_map.items():
            object_dir = self._object_dir(root_dir, object_type)
            if not object_dir.exists():
                continue
            for json_path in sorted(object_dir.glob("*.json")):
                issues.extend(
                    self._validate_file(
                        json_path=json_path,
                        object_type=object_type,
                        schema_path=schema_path,
                    )
                )
        return issues

    def _schema_map(self, schema_dir: Path) -> Dict[str, Path]:
        result: Dict[str, Path] = {}
        for path in sorted(schema_dir.glob("*.schema.json")):
            object_type = path.name.replace(".schema.json", "")
            if object_type:
                result[object_type] = path
        return result

    def _get_validator(self, schema_path: Path) -> Draft7Validator:
        if schema_path in self._validators:
            return self._validators[schema_path]

        with schema_path.open("r", encoding="utf-8") as f:
            schema = json.load(f)

        schema_uri = schema_path.resolve().as_uri()
        resolver = RefResolver(
            base_uri=schema_uri,
            referrer=schema,
            store=self._schema_store(schema_path.parent),
        )
        validator = Draft7Validator(schema=schema, resolver=resolver)
        self._validators[schema_path] = validator
        return validator

    def _validate_file(
        self,
        *,
        json_path: Path,
        object_type: str,
        schema_path: Path,
    ) -> List[ValidationIssue]:
        try:
            with json_path.open("r", encoding="utf-8") as f:
                payload = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            return [
                ValidationIssue(
                    path=json_path,
                    object_type=object_type,
                    message=f"Failed to load JSON: {exc}",
                    schema_path=schema_path,
                    instance_path=None,
                )
            ]

        validator = self._get_validator(schema_path)
        errors = sorted(validator.iter_errors(payload), key=lambda err: list(err.path))
        if not errors:
            return []

        issues: List[ValidationIssue] = []
        for error in errors:
            issues.append(
                ValidationIssue(
                    path=json_path,
                    object_type=object_type,
                    message=error.message,
                    schema_path=schema_path,
                    instance_path=_format_instance_path(error.path),
                )
            )
        return issues

    @staticmethod
    def _object_dir(root_dir: Path, object_type: str) -> Path:
        if object_type.endswith("s"):
            name = object_type
        else:
            name = f"{object_type}s"
        return root_dir / name

    def _schema_store(self, schema_dir: Path) -> Dict[str, Any]:
        store = self._schema_stores.get(schema_dir)
        if store is not None:
            return store
        store = {}
        if schema_dir.exists():
            for schema_path in sorted(schema_dir.glob("*.schema.json")):
                with schema_path.open("r", encoding="utf-8") as f:
                    schema = json.load(f)
                schema_uri = schema_path.resolve().as_uri()
                store[schema_uri] = schema
                schema_id = schema.get("$id")
                if isinstance(schema_id, str) and schema_id:
                    store[schema_id] = schema
        self._schema_stores[schema_dir] = store
        return store

    def _validate_references(self) -> List[ValidationIssue]:
        """
        Validate referential integrity across entities.
        
        Checks:
        - Device instances reference valid device_type_ids (library or project)
        - Device instances reference valid connector_type_ids in ports
        - Nets reference valid device_instance_ids
        """
        issues: List[ValidationIssue] = []
        
        # Build lookup sets for valid IDs
        device_type_ids = self._collect_ids(self.library_root, "device_type")
        device_type_ids.update(self._collect_ids(self.project_root / "library", "device_type"))
        
        connector_type_ids = self._collect_ids(self.library_root, "connector_type")
        connector_type_ids.update(self._collect_ids(self.project_root / "library", "connector_type"))
        
        device_instance_ids = self._collect_ids(self.project_root, "device_instance")
        
        # Validate device instances
        device_instance_dir = self._object_dir(self.project_root, "device_instance")
        if device_instance_dir.exists():
            for json_path in sorted(device_instance_dir.glob("*.json")):
                with json_path.open("r", encoding="utf-8") as f:
                    instance = json.load(f)
                
                # Check device_type_id
                device_type_id = instance.get("device_type_id")
                if device_type_id and device_type_id not in device_type_ids:
                    issues.append(
                        ValidationIssue(
                            path=json_path,
                            object_type="device_instance",
                            message=f"Invalid device_type_id reference: '{device_type_id}' not found in library",
                            instance_path="$.device_type_id",
                        )
                    )
                
                # Check connector_type_ids in ports
                ports = instance.get("ports") or []
                for idx, port in enumerate(ports):
                    connector_type_id = port.get("connector_type_id")
                    if connector_type_id and connector_type_id not in connector_type_ids:
                        issues.append(
                            ValidationIssue(
                                path=json_path,
                                object_type="device_instance",
                                message=f"Invalid connector_type_id reference: '{connector_type_id}' not found in library",
                                instance_path=f"$.ports[{idx}].connector_type_id",
                            )
                        )
        
        # Validate nets
        net_dir = self._object_dir(self.project_root, "net")
        if net_dir.exists():
            for json_path in sorted(net_dir.glob("*.json")):
                with json_path.open("r", encoding="utf-8") as f:
                    net = json.load(f)
                
                # Check device_instance_ids in connections
                connections = net.get("connections") or []
                for idx, conn in enumerate(connections):
                    device_instance_id = conn.get("device_instance_id")
                    if device_instance_id and device_instance_id not in device_instance_ids:
                        issues.append(
                            ValidationIssue(
                                path=json_path,
                                object_type="net",
                                message=f"Invalid device_instance_id reference: '{device_instance_id}' not found in project",
                                instance_path=f"$.connections[{idx}].device_instance_id",
                            )
                        )
        
        return issues
    
    def _collect_ids(self, root_dir: Path, object_type: str) -> set:
        """Collect all IDs for a given object type from JSON files."""
        ids = set()
        object_dir = self._object_dir(root_dir, object_type)
        if object_dir.exists():
            for json_path in sorted(object_dir.glob("*.json")):
                try:
                    with json_path.open("r", encoding="utf-8") as f:
                        data = json.load(f)
                    obj_id = data.get("id")
                    if obj_id:
                        ids.add(obj_id)
                except (OSError, json.JSONDecodeError):
                    pass  # Skip invalid files
        return ids


def _format_instance_path(path_parts: Iterable[Any]) -> str:
    parts = [str(part) for part in path_parts]
    if not parts:
        return "$"
    return "$." + ".".join(parts)
