from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional

from ._base_repo import BaseJsonRepository
from ._base_repo import JsonDict
from ..config.paths import default_project_root, default_project_schema_dir
from .library_repo import LibraryRepository


class ProjectRepository(BaseJsonRepository):
    """
    Repository for project-level data (device instances, nets, views).

    The default root and schema directories are resolved from config/paths.json.
    
    Supports project-local library resolution: device types, connector types, and enums
    are first resolved from the project's library/ subdirectory, falling back to the
    main library if not found.
    """

    def __init__(
        self,
        root_dir: Path | str | None = None,
        schema_dir: Path | str | None = None,
        *,
        validate_on_load: bool = True,
        validate_on_save: bool = True,
        library_repo: LibraryRepository | None = None,
    ) -> None:
        base_root = default_project_root()
        base_schema = default_project_schema_dir()

        super().__init__(
            root_dir=Path(root_dir) if root_dir is not None else base_root,
            schema_dir=Path(schema_dir) if schema_dir is not None else base_schema,
            validate_on_load=validate_on_load,
            validate_on_save=validate_on_save,
        )
        
        # Main library repository (fallback)
        self._main_library_repo = library_repo or LibraryRepository()
        
        # Project-local library repository (priority)
        project_library_path = self.root_dir / "library"
        if project_library_path.exists():
            self._project_library_repo: LibraryRepository | None = LibraryRepository(
                root_dir=project_library_path,
                schema_dir=project_library_path / "schemas",
                enums_dir=project_library_path / "enums",
                validate_on_load=validate_on_load,
                validate_on_save=validate_on_save,
            )
        else:
            self._project_library_repo = None

    # ---- CRUD helpers ----------------------------------------------
    def get_device_instance(self, instance_id: str) -> JsonDict:
        return self.get("device_instance", instance_id)

    def list_device_instances(self) -> Dict[str, JsonDict]:
        return self.list("device_instance")

    def create_device_instance(self, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        self._ensure_missing("device_instance", object_id)
        return self.save("device_instance", obj)

    def update_device_instance(self, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        self._ensure_existing("device_instance", object_id)
        return self.save("device_instance", obj)

    def get_net(self, net_id: str) -> JsonDict:
        return self.get("net", net_id)

    def list_nets(self) -> Dict[str, JsonDict]:
        return self.list("net")

    def create_net(self, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        self._ensure_missing("net", object_id)
        return self.save("net", obj)

    def update_net(self, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        self._ensure_existing("net", object_id)
        return self.save("net", obj)

    def get_view(self, view_id: str) -> JsonDict:
        return self.get("view", view_id)

    def list_views(self) -> Dict[str, JsonDict]:
        return self.list("view")

    def create_view(self, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        self._ensure_missing("view", object_id)
        return self.save("view", obj)

    def update_view(self, obj: JsonDict) -> Path:
        object_id = self._extract_id(obj)
        self._ensure_existing("view", object_id)
        return self.save("view", obj)

    # ---- Project-local library resolution --------------------------
    def get_device_type(self, device_type_id: str) -> JsonDict:
        """
        Resolve device type from project library first, then fallback to main library.
        """
        if self._project_library_repo:
            try:
                return self._project_library_repo.get_device_type(device_type_id)
            except FileNotFoundError:
                pass
        return self._main_library_repo.get_device_type(device_type_id)

    def list_device_types(self) -> Dict[str, JsonDict]:
        """
        List all device types from project library, with main library as fallback.
        Project-local types override main library types with the same ID.
        """
        result: Dict[str, JsonDict] = {}
        # Load main library first
        result.update(self._main_library_repo.list_device_types())
        # Override with project-local library
        if self._project_library_repo:
            result.update(self._project_library_repo.list_device_types())
        return result

    def get_connector_type(self, connector_type_id: str) -> JsonDict:
        """
        Resolve connector type from project library first, then fallback to main library.
        """
        if self._project_library_repo:
            try:
                return self._project_library_repo.get("connector_type", connector_type_id)
            except FileNotFoundError:
                pass
        return self._main_library_repo.get("connector_type", connector_type_id)

    def list_connector_types(self) -> Dict[str, JsonDict]:
        """
        List all connector types from project library, with main library as fallback.
        """
        result: Dict[str, JsonDict] = {}
        # Load main library first
        result.update(self._main_library_repo.list("connector_type"))
        # Override with project-local library
        if self._project_library_repo:
            result.update(self._project_library_repo.list("connector_type"))
        return result

    def get_enum(self, enum_name: str) -> JsonDict:
        """
        Resolve enum from project library first, then fallback to main library.
        """
        if self._project_library_repo:
            try:
                return self._project_library_repo.get_enum(enum_name)
            except FileNotFoundError:
                pass
        return self._main_library_repo.get_enum(enum_name)

    @property
    def project_library_path(self) -> Path | None:
        """Return the path to the project-local library, if it exists."""
        if self._project_library_repo:
            return self._project_library_repo.root_dir
        return None

    @property
    def main_library_repo(self) -> LibraryRepository:
        """Access the main library repository."""
        return self._main_library_repo

    @property
    def project_library_repo(self) -> LibraryRepository | None:
        """Access the project-local library repository, if it exists."""
        return self._project_library_repo

    # ---- Helper queries --------------------------------------------
    def list_device_instances_by_class(
        self,
        *,
        device_class: Optional[str] = None,
        subclass: Optional[str] = None,
    ) -> Dict[str, JsonDict]:
        """
        Return device instances whose device types match the given class/subclass.
        Uses project-local library resolution.
        """
        instances = self.list_device_instances()
        if device_class is None and subclass is None:
            return instances

        result: Dict[str, JsonDict] = {}
        for instance_id, instance in instances.items():
            device_type_id = instance.get("device_type_id")
            if not isinstance(device_type_id, str) or not device_type_id:
                continue
            try:
                device_type = self.get_device_type(device_type_id)
            except FileNotFoundError:
                continue
            if device_class and device_type.get("device_class") != device_class:
                continue
            if subclass and device_type.get("subclass") != subclass:
                continue
            result[instance_id] = instance

        return result

    def list_nets_touching_pin(
        self,
        *,
        device_instance_id: str,
        port_id: str,
        pin_id: str,
    ) -> List[JsonDict]:
        """
        Return nets that include the specified (device_instance_id, port_id, pin_id).
        """
        matches: List[JsonDict] = []
        for net in self.list_nets().values():
            connections = net.get("connections") or []
            if not isinstance(connections, Iterable):
                continue
            for conn in connections:
                if not isinstance(conn, dict):
                    continue
                if (
                    conn.get("device_instance_id") == device_instance_id
                    and conn.get("port_id") == port_id
                    and conn.get("pin_id") == pin_id
                ):
                    matches.append(net)
                    break
        return matches

    # ---- Internals --------------------------------------------------
    def _ensure_existing(self, object_type: str, object_id: str) -> None:
        path = self._object_path(object_type, object_id)
        if not path.exists():
            raise FileNotFoundError(f"{object_type} '{object_id}' does not exist")

    def _ensure_missing(self, object_type: str, object_id: str) -> None:
        path = self._object_path(object_type, object_id)
        if path.exists():
            raise FileExistsError(f"{object_type} '{object_id}' already exists")
