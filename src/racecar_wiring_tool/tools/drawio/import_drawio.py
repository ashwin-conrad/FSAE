from __future__ import annotations

import argparse
import base64
import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple
import urllib.parse
import xml.etree.ElementTree as ET
import zlib

from ...data_access.layout_repo import LayoutRepository
from ...config.paths import default_project_root


logger = logging.getLogger(__name__)


NODE_ATTR_REF_TYPE = "data-ref-type"
NODE_ATTR_REF_ID = "data-ref-id"
NODE_ATTR_DEVICE_INSTANCE_ID = "data-device-instance-id"
NODE_ATTR_SYMBOL_ID = "data-symbol-id"
EDGE_ATTR_NET_ID = "data-net-id"


def _parse_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_style(style: str | None) -> Dict[str, str]:
    if not style:
        return {}
    result: Dict[str, str] = {}
    for part in style.split(";"):
        if not part:
            continue
        if "=" in part:
            key, val = part.split("=", 1)
            result[key] = val
        else:
            result[part] = ""
    return result


def _rotation_from_cell(cell: ET.Element, geom: ET.Element | None) -> float | None:
    if geom is not None:
        rotation = _parse_float(geom.get("rotation"))
        if rotation is not None:
            return rotation
    style = _parse_style(cell.get("style"))
    return _parse_float(style.get("rotation"))


def _decode_diagram_payload(payload: str) -> str:
    raw = urllib.parse.unquote(payload)
    data = base64.b64decode(raw)
    for wbits in (-15, 15):
        try:
            return zlib.decompress(data, wbits).decode("utf-8")
        except zlib.error:
            continue
    raise ValueError("Unable to decode draw.io diagram payload")


def _diagram_to_graph_model(diagram: ET.Element) -> ET.Element:
    for child in diagram:
        if child.tag == "mxGraphModel":
            return child

    text = (diagram.text or "").strip()
    if text.startswith("<mxGraphModel"):
        return ET.fromstring(text)
    if text:
        xml = _decode_diagram_payload(text)
        return ET.fromstring(xml)

    raise ValueError("diagram element does not contain an mxGraphModel")


def _select_diagram(mxfile: ET.Element, view_id: str | None) -> ET.Element:
    diagrams = list(mxfile.findall("diagram"))
    if not diagrams:
        raise ValueError("mxfile contains no diagram elements")
    if view_id:
        for diagram in diagrams:
            if diagram.get("id") == view_id or diagram.get("name") == view_id:
                return diagram
    if view_id and len(diagrams) > 1:
        logger.warning(
            "No diagram matched view_id '%s'; using first diagram '%s'.",
            view_id,
            diagrams[0].get("name") or diagrams[0].get("id") or "<unnamed>",
        )
    return diagrams[0]


def _load_graph_model(drawio_path: Path, view_id: str | None) -> ET.Element:
    tree = ET.parse(drawio_path)
    root = tree.getroot()

    if root.tag == "mxGraphModel":
        return root
    if root.tag == "diagram":
        return _diagram_to_graph_model(root)
    if root.tag == "mxfile":
        diagram = _select_diagram(root, view_id)
        return _diagram_to_graph_model(diagram)

    raise ValueError(f"Unsupported draw.io root element '{root.tag}'")


def _collect_cells(graph_root: ET.Element) -> Tuple[Dict[str, ET.Element], Dict[str, ET.Element], List[str]]:
    nodes: Dict[str, ET.Element] = {}
    edges: Dict[str, ET.Element] = {}
    duplicates: List[str] = []

    for cell in graph_root.iter("mxCell"):
        cell_id = cell.get("id")
        if not cell_id or cell_id in {"0", "1"}:
            continue
        if cell.get("vertex") == "1":
            if cell_id in nodes:
                duplicates.append(cell_id)
            nodes[cell_id] = cell
        elif cell.get("edge") == "1":
            if cell_id in edges:
                duplicates.append(cell_id)
            edges[cell_id] = cell

    return nodes, edges, duplicates


def _extract_waypoints(cell: ET.Element) -> List[Dict[str, float]]:
    geom = cell.find("mxGeometry")
    if geom is None:
        return []
    points = geom.find("Array[@as='points']")
    if points is None:
        return []
    result: List[Dict[str, float]] = []
    for point in points.findall("mxPoint"):
        x = _parse_float(point.get("x"))
        y = _parse_float(point.get("y"))
        if x is None or y is None:
            continue
        result.append({"x": x, "y": y})
    return result


def _apply_node_layout(node: Dict[str, Any], cell: ET.Element, *, node_id: str) -> None:
    geom = cell.find("mxGeometry")
    if geom is None:
        logger.warning("Node '%s' is missing geometry; skipping layout update.", node_id)
        return

    x = _parse_float(geom.get("x"))
    y = _parse_float(geom.get("y"))
    if x is not None or y is not None:
        position = node.get("position")
        if not isinstance(position, dict):
            position = {}
        if x is None:
            x = position.get("x", 0.0)
        if y is None:
            y = position.get("y", 0.0)
        node["position"] = {"x": x, "y": y}

    width = _parse_float(geom.get("width"))
    height = _parse_float(geom.get("height"))
    if width is not None or height is not None:
        size = node.get("size")
        if not isinstance(size, dict):
            size = {}
        if width is None:
            width = size.get("width", 0.0)
        if height is None:
            height = size.get("height", 0.0)
        node["size"] = {"width": width, "height": height}

    rotation = _rotation_from_cell(cell, geom)
    if rotation is not None:
        props = node.get("properties")
        if not isinstance(props, dict):
            props = {}
        props["rotation"] = rotation
        node["properties"] = props


def _apply_edge_layout(edge: Dict[str, Any], cell: ET.Element) -> None:
    edge["waypoints"] = _extract_waypoints(cell)


def _warn_node_mismatch(node: Dict[str, Any], cell: ET.Element) -> None:
    ref_type = cell.get(NODE_ATTR_REF_TYPE)
    ref_id = cell.get(NODE_ATTR_REF_ID)
    device_instance_id = cell.get(NODE_ATTR_DEVICE_INSTANCE_ID)

    node_ref_type = node.get("ref_type")
    node_ref_id = node.get("ref_id")

    if ref_type and ref_type != node_ref_type:
        logger.warning(
            "Node '%s' ref_type mismatch (view: %s, draw.io: %s).",
            node.get("id"),
            node_ref_type,
            ref_type,
        )
    if ref_id and ref_id != node_ref_id:
        logger.warning(
            "Node '%s' ref_id mismatch (view: %s, draw.io: %s).",
            node.get("id"),
            node_ref_id,
            ref_id,
        )
    if device_instance_id and device_instance_id != node_ref_id:
        logger.warning(
            "Node '%s' device_instance_id mismatch (view: %s, draw.io: %s).",
            node.get("id"),
            node_ref_id,
            device_instance_id,
        )


def _warn_edge_mismatch(edge: Dict[str, Any], cell: ET.Element) -> None:
    source = cell.get("source")
    target = cell.get("target")
    net_id = cell.get(EDGE_ATTR_NET_ID)

    if source and source != edge.get("source_node_id"):
        logger.warning(
            "Edge '%s' source mismatch (view: %s, draw.io: %s).",
            edge.get("id"),
            edge.get("source_node_id"),
            source,
        )
    if target and target != edge.get("target_node_id"):
        logger.warning(
            "Edge '%s' target mismatch (view: %s, draw.io: %s).",
            edge.get("id"),
            edge.get("target_node_id"),
            target,
        )
    if net_id and net_id != edge.get("net_id"):
        logger.warning(
            "Edge '%s' net_id mismatch (view: %s, draw.io: %s).",
            edge.get("id"),
            edge.get("net_id"),
            net_id,
        )


def _build_node_from_cell(cell: ET.Element) -> Dict[str, Any] | None:
    node_id = cell.get("id")
    if not node_id:
        return None

    geom = cell.find("mxGeometry")
    if geom is None:
        return None
    x = _parse_float(geom.get("x"))
    y = _parse_float(geom.get("y"))
    if x is None or y is None:
        return None

    ref_type = cell.get(NODE_ATTR_REF_TYPE)
    ref_id = cell.get(NODE_ATTR_REF_ID)
    if not ref_type or not ref_id:
        device_instance_id = cell.get(NODE_ATTR_DEVICE_INSTANCE_ID)
        if device_instance_id:
            ref_type = "device_instance"
            ref_id = device_instance_id
    if not ref_type or not ref_id:
        return None

    node: Dict[str, Any] = {
        "id": node_id,
        "label": cell.get("value") or node_id,
        "ref_type": ref_type,
        "ref_id": ref_id,
        "position": {"x": x, "y": y},
    }

    width = _parse_float(geom.get("width"))
    height = _parse_float(geom.get("height"))
    if width is not None or height is not None:
        node["size"] = {"width": width or 0.0, "height": height or 0.0}

    rotation = _rotation_from_cell(cell, geom)
    if rotation is not None:
        node["properties"] = {"rotation": rotation}

    symbol_id = cell.get(NODE_ATTR_SYMBOL_ID)
    if symbol_id:
        props = node.get("properties")
        if not isinstance(props, dict):
            props = {}
        props["symbol_id"] = symbol_id
        node["properties"] = props

    return node


def _build_edge_from_cell(cell: ET.Element) -> Dict[str, Any] | None:
    edge_id = cell.get("id")
    source = cell.get("source")
    target = cell.get("target")
    if not edge_id or not source or not target:
        return None

    edge: Dict[str, Any] = {
        "id": edge_id,
        "source_node_id": source,
        "target_node_id": target,
    }

    label = cell.get("value")
    if label:
        edge["label"] = label

    net_id = cell.get(EDGE_ATTR_NET_ID)
    if net_id:
        edge["net_id"] = net_id

    waypoints = _extract_waypoints(cell)
    if waypoints:
        edge["waypoints"] = waypoints

    return edge


def import_drawio(
    project_root: Path,
    drawio_path: Path,
    view_id: str,
    *,
    allow_structural_changes: bool = False,
) -> None:
    repo = LayoutRepository(root_dir=project_root)
    view = repo.get_view(view_id)

    view_nodes = view.get("nodes") or []
    view_edges = view.get("edges") or []
    node_by_id = {node.get("id"): node for node in view_nodes if isinstance(node, dict)}
    edge_by_id = {edge.get("id"): edge for edge in view_edges if isinstance(edge, dict)}

    graph_model = _load_graph_model(drawio_path, view_id)
    graph_root = graph_model.find("root")
    if graph_root is None:
        raise ValueError("draw.io graph model missing root element")

    drawio_nodes, drawio_edges, duplicates = _collect_cells(graph_root)
    if duplicates:
        logger.warning("Duplicate cell ids detected: %s", ", ".join(sorted(set(duplicates))))

    for node_id, cell in drawio_nodes.items():
        existing = node_by_id.get(node_id)
        if existing:
            _apply_node_layout(existing, cell, node_id=node_id)
            if allow_structural_changes:
                ref_type = cell.get(NODE_ATTR_REF_TYPE)
                ref_id = cell.get(NODE_ATTR_REF_ID)
                if ref_type:
                    existing["ref_type"] = ref_type
                if ref_id:
                    existing["ref_id"] = ref_id
                device_instance_id = cell.get(NODE_ATTR_DEVICE_INSTANCE_ID)
                if device_instance_id and existing.get("ref_type") == "device_instance":
                    existing["ref_id"] = device_instance_id
            else:
                _warn_node_mismatch(existing, cell)
        else:
            if allow_structural_changes:
                new_node = _build_node_from_cell(cell)
                if new_node:
                    view_nodes.append(new_node)
                    node_by_id[node_id] = new_node
                    logger.info("Added new node '%s' from draw.io.", node_id)
                else:
                    logger.warning(
                        "Skipping new node '%s' (missing required attributes).",
                        node_id,
                    )
            else:
                logger.warning("Ignoring extra draw.io node '%s'.", node_id)

    for edge_id, cell in drawio_edges.items():
        existing = edge_by_id.get(edge_id)
        if existing:
            _apply_edge_layout(existing, cell)
            if allow_structural_changes:
                source = cell.get("source")
                target = cell.get("target")
                if source:
                    existing["source_node_id"] = source
                if target:
                    existing["target_node_id"] = target
                net_id = cell.get(EDGE_ATTR_NET_ID)
                if net_id:
                    existing["net_id"] = net_id
            else:
                _warn_edge_mismatch(existing, cell)
        else:
            if allow_structural_changes:
                new_edge = _build_edge_from_cell(cell)
                if new_edge:
                    view_edges.append(new_edge)
                    edge_by_id[edge_id] = new_edge
                    logger.info("Added new edge '%s' from draw.io.", edge_id)
                else:
                    logger.warning(
                        "Skipping new edge '%s' (missing required attributes).",
                        edge_id,
                    )
            else:
                logger.warning("Ignoring extra draw.io edge '%s'.", edge_id)

    missing_nodes = sorted(set(node_by_id.keys()) - set(drawio_nodes.keys()))
    if missing_nodes:
        if allow_structural_changes:
            logger.info(
                "View nodes not present in draw.io (kept): %s",
                ", ".join(missing_nodes),
            )
        else:
            logger.warning(
                "View nodes missing from draw.io (ignored): %s",
                ", ".join(missing_nodes),
            )

    missing_edges = sorted(set(edge_by_id.keys()) - set(drawio_edges.keys()))
    if missing_edges:
        if allow_structural_changes:
            logger.info(
                "View edges not present in draw.io (kept): %s",
                ", ".join(missing_edges),
            )
        else:
            logger.warning(
                "View edges missing from draw.io (ignored): %s",
                ", ".join(missing_edges),
            )

    view["nodes"] = view_nodes
    view["edges"] = view_edges
    repo.save_view(view)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Import layout updates from a draw.io diagram into a view.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    parser.add_argument(
        "--view-id",
        required=True,
        help="View identifier to update.",
    )
    parser.add_argument(
        "--allow-structural-changes",
        action="store_true",
        help="Allow structural updates when draw.io differs from JSON.",
    )
    parser.add_argument(
        "diagram",
        type=Path,
        help="Path to the input .drawio file.",
    )

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    import_drawio(
        args.project_root,
        args.diagram,
        args.view_id,
        allow_structural_changes=args.allow_structural_changes,
    )


if __name__ == "__main__":
    main()
