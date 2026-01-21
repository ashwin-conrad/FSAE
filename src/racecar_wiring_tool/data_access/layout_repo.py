from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from ._base_repo import BaseJsonRepository
from ._base_repo import JsonDict
from ..config.paths import default_project_root, default_project_schema_dir
from .project_repo import ProjectRepository


class LayoutRepository(BaseJsonRepository):
    """
    Repository specialized for view/layout-oriented structures within a project.

    This is a thin semantic wrapper around BaseJsonRepository. It uses the same
    default root and schema directories as ProjectRepository but provides
    convenience methods for working with views specifically.
    """

    def __init__(
        self,
        root_dir: Path | str | None = None,
        schema_dir: Path | str | None = None,
        *,
        validate_on_load: bool = True,
        validate_on_save: bool = True,
    ) -> None:
        base_root = default_project_root()
        base_schema = default_project_schema_dir()

        super().__init__(
            root_dir=Path(root_dir) if root_dir is not None else base_root,
            schema_dir=Path(schema_dir) if schema_dir is not None else base_schema,
            validate_on_load=validate_on_load,
            validate_on_save=validate_on_save,
        )

    # Convenience helpers for view-centric operations -----------------
    def get_view(self, view_id: str) -> JsonDict:
        """Return a view by id."""
        return self.get("view", view_id)

    def list_views(self) -> Dict[str, JsonDict]:
        """Return all views keyed by id."""
        return self.list("view")

    def save_view(self, view_obj: JsonDict, *, project_repo: Optional[ProjectRepository] = None) -> Path:
        """Save a view with optional reference validation."""
        if project_repo is not None:
            self._validate_view_references(view_obj, project_repo)
        return self.save("view", view_obj)

    def get_node(self, view_id: str, node_id: str) -> JsonDict:
        """Return a node from a view by id."""
        view = self.get_view(view_id)
        for node in view.get("nodes") or []:
            if isinstance(node, dict) and node.get("id") == node_id:
                return node
        raise KeyError(f"View node '{node_id}' not found in view '{view_id}'")

    def save_node(
        self,
        view_id: str,
        node_obj: JsonDict,
        *,
        project_repo: Optional[ProjectRepository] = None,
    ) -> Path:
        """Insert or update a node inside a view."""
        view = self.get_view(view_id)
        nodes = view.get("nodes") or []
        if not isinstance(nodes, list):
            nodes = []
        node_id = self._extract_id(node_obj)
        updated = False
        for idx, node in enumerate(nodes):
            if isinstance(node, dict) and node.get("id") == node_id:
                nodes[idx] = node_obj
                updated = True
                break
        if not updated:
            nodes.append(node_obj)
        view["nodes"] = nodes
        if project_repo is not None:
            self._validate_view_references(view, project_repo)
        return self.save("view", view)

    def get_edge(self, view_id: str, edge_id: str) -> JsonDict:
        """Return an edge from a view by id."""
        view = self.get_view(view_id)
        for edge in view.get("edges") or []:
            if isinstance(edge, dict) and edge.get("id") == edge_id:
                return edge
        raise KeyError(f"View edge '{edge_id}' not found in view '{view_id}'")

    def save_edge(
        self,
        view_id: str,
        edge_obj: JsonDict,
        *,
        project_repo: Optional[ProjectRepository] = None,
    ) -> Path:
        """Insert or update an edge inside a view."""
        view = self.get_view(view_id)
        edges = view.get("edges") or []
        if not isinstance(edges, list):
            edges = []
        edge_id = self._extract_id(edge_obj)
        updated = False
        for idx, edge in enumerate(edges):
            if isinstance(edge, dict) and edge.get("id") == edge_id:
                edges[idx] = edge_obj
                updated = True
                break
        if not updated:
            edges.append(edge_obj)
        view["edges"] = edges
        if project_repo is not None:
            self._validate_view_references(view, project_repo)
        return self.save("view", view)

    # ---- Internals --------------------------------------------------
    def _validate_view_references(self, view: JsonDict, project_repo: ProjectRepository) -> None:
        """Minimal reference checks against project data."""
        node_ids = set()
        for node in view.get("nodes") or []:
            if not isinstance(node, dict):
                continue
            node_id = node.get("id")
            if isinstance(node_id, str):
                node_ids.add(node_id)
            ref_type = node.get("ref_type")
            ref_id = node.get("ref_id")
            if ref_type == "device_instance" and isinstance(ref_id, str):
                project_repo.get_device_instance(ref_id)
            if ref_type == "net" and isinstance(ref_id, str):
                project_repo.get_net(ref_id)

        for edge in view.get("edges") or []:
            if not isinstance(edge, dict):
                continue
            source = edge.get("source_node_id")
            target = edge.get("target_node_id")
            if source and source not in node_ids:
                raise ValueError(f"Edge source_node_id '{source}' not found in view nodes")
            if target and target not in node_ids:
                raise ValueError(f"Edge target_node_id '{target}' not found in view nodes")
            net_id = edge.get("net_id")
            if isinstance(net_id, str):
                project_repo.get_net(net_id)
