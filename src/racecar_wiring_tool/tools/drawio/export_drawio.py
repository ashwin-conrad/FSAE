from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
import xml.etree.ElementTree as ET
import base64
import zlib

from ...data_access.layout_repo import LayoutRepository
from ...config.paths import default_project_root, DRAWIO_CONFIG_DIR, DRAWIO_TEMPLATES_DIR


DEFAULT_NODE_WIDTH = 120.0
DEFAULT_NODE_HEIGHT = 80.0

NODE_ATTR_REF_TYPE = "data-ref-type"
NODE_ATTR_REF_ID = "data-ref-id"
NODE_ATTR_DEVICE_INSTANCE_ID = "data-device-instance-id"
NODE_ATTR_SYMBOL_ID = "data-symbol-id"
EDGE_ATTR_NET_ID = "data-net-id"


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _set_attr(attrs: Dict[str, str], key: str, value: Any) -> None:
    if value is None:
        return
    attrs[key] = _stringify(value)


def _sorted_by_id(items: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(items, key=lambda obj: _stringify(obj.get("id", "")))


def _rotation_from_node(node: Dict[str, Any]) -> float | None:
    props = node.get("properties")
    if isinstance(props, dict):
        rotation = props.get("rotation")
        if isinstance(rotation, (int, float)):
            return float(rotation)
    return None


def _load_diagram_styles() -> Dict[str, Any]:
    """Load diagram styles configuration."""
    styles_path = DRAWIO_CONFIG_DIR / "diagram_styles.json"
    with open(styles_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_diagram_layout() -> Dict[str, Any]:
    """Load diagram layout configuration."""
    layout_path = DRAWIO_CONFIG_DIR / "diagram_layout.json"
    with open(layout_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_template(template_name: str = "template.drawio") -> Optional[ET.Element]:
    """Load the draw.io template XML."""
    template_path = DRAWIO_TEMPLATES_DIR / template_name
    if not template_path.exists():
        return None
    
    tree = ET.parse(template_path)
    return tree.getroot()


def _get_layer_id_for_ref_type(ref_type: str, layout_config: Dict[str, Any]) -> str:
    """Map ViewNode ref_type to template layer ID, driven by diagram_layout.json."""
    layer_map = layout_config.get("layer_map", {})
    default_map = {
        "device_instance": "LAYER:DEVICES",
        "port": "LAYER:PORTS",
        "waypoint": "LAYER:WAYPOINTS",
    }
    return layer_map.get(ref_type, default_map.get(ref_type, "LAYER:REFERENCE"))


def _build_node_style(
    node: Dict[str, Any],
    styles_config: Dict[str, Any]
) -> str:
    """Build draw.io style string for a node based on its type and properties."""
    ref_type = node.get("ref_type")
    props = node.get("properties", {})
    
    style_parts = []
    
    if ref_type == "device_instance":
        default_style = styles_config.get("default_styles", {}).get("device", {})
        style_parts.append("fillColor=none")
        style_parts.append(f"strokeColor={default_style.get('strokeColor', '#000000')}")
        style_parts.append(f"strokeWidth={default_style.get('strokeWidth', 2)}")
        style_parts.append("shape=rectangle")
        
    elif ref_type == "port":
        default_style = styles_config.get("default_styles", {}).get("port", {})
        gender = props.get("gender", "female")
        gender_style = styles_config.get("gender_styles", {}).get(gender, {})
        
        style_parts.append("fillColor=none")
        style_parts.append(f"strokeColor={default_style.get('strokeColor', '#000000')}")
        
        # Apply gender-based border style
        if gender_style.get("border_style") == "dashed":
            style_parts.append("dashed=1")
        elif gender_style.get("border_style") == "dotted":
            style_parts.append("dashed=1;dashPattern=1 4")
        
        style_parts.append(f"strokeWidth={gender_style.get('border_width', 1)}")
        style_parts.append("shape=rectangle")
        
    elif ref_type == "waypoint":
        default_style = styles_config.get("default_styles", {}).get("waypoint", {})
        style_parts.append("fillColor=none")
        style_parts.append(f"strokeColor={default_style.get('strokeColor', '#FF0000')}")
        style_parts.append("shape=ellipse")
        style_parts.append(f"opacity={default_style.get('opacity', 0)}")
    
    return ";".join(style_parts) if style_parts else ""


def _build_edge_style(
    edge: Dict[str, Any],
    styles_config: Dict[str, Any]
) -> str:
    """Build draw.io style string for an edge based on net properties."""
    props = edge.get("properties", {})
    
    # Check for color override in edge properties
    stroke_color = props.get("color")
    
    # If no override, look up by signal_role
    if not stroke_color:
        signal_role = props.get("signal_role")
        if signal_role:
            signal_colors = styles_config.get("signal_role_colors", {})
            stroke_color = signal_colors.get(signal_role)
    
    # Fallback to electrical_class
    if not stroke_color:
        electrical_class = props.get("electrical_class")
        if electrical_class:
            class_colors = styles_config.get("electrical_class_colors", {})
            stroke_color = class_colors.get(electrical_class)
    
    # Final fallback
    if not stroke_color:
        stroke_color = "#000000"
    
    # Determine line width
    signal_role = props.get("signal_role")
    line_widths = styles_config.get("line_width_by_signal", {})
    stroke_width = line_widths.get(signal_role, line_widths.get("default", 1))
    
    style_parts = [
        f"strokeColor={stroke_color}",
        f"strokeWidth={stroke_width}",
        "html=1",
        "exitX=0.5",
        "exitY=0.5",
        "entryX=0.5",
        "entryY=0.5"
    ]
    
    return ";".join(style_parts)


def _calculate_absolute_position(
    node: Dict[str, Any],
    all_nodes: List[Dict[str, Any]]
) -> tuple[float, float]:
    """
    Calculate absolute position for a node.
    For waypoints with parent_port_node_id, calculates from parent position + relative offset.
    """
    props = node.get("properties", {})
    parent_port_node_id = props.get("parent_port_node_id")
    
    if parent_port_node_id:
        # Find parent port node
        parent_node = next((n for n in all_nodes if n.get("id") == parent_port_node_id), None)
        if parent_node:
            parent_pos = parent_node.get("position", {})
            parent_size = parent_node.get("size", {})
            
            # Get relative offset from extensions
            extensions = node.get("extensions", {})
            rel_offset = extensions.get("relative_offset", {})
            
            # Calculate waypoint position at port center + relative offset
            x = parent_pos.get("x", 0) + (parent_size.get("width", 0) / 2) + rel_offset.get("x", 0)
            y = parent_pos.get("y", 0) + (parent_size.get("height", 0) / 2) + rel_offset.get("y", 0)
            
            return x, y
    
    # Use node's own position
    position = node.get("position", {})
    return position.get("x", 0.0), position.get("y", 0.0)


def export_drawio(
    project_root: Path,
    view_id: str,
    output_path: Path,
    use_template: bool = True
) -> None:
    repo = LayoutRepository(root_dir=project_root)
    view = repo.get_view(view_id)

    nodes = _sorted_by_id(view.get("nodes") or [])
    edges = _sorted_by_id(view.get("edges") or [])

    from collections import Counter

    ref_type_counts = Counter(n.get("ref_type") for n in nodes)
    print(f"[export_drawio] node counts by ref_type: {dict(ref_type_counts)}")
    print(f"[export_drawio] edge count: {len(edges)}")
    
    # Load styling and layout configuration
    styles_config = _load_diagram_styles()
    layout_config = _load_diagram_layout()
    label_templates = styles_config.get("label_templates", {})

    # Try to load template
    mxfile = _load_template() if use_template else None
    
    if mxfile is not None:
        # Use template - find the HARNESS_OVERVIEW diagram
        diagram = mxfile.find(".//diagram[@id='PAGE:HARNESS_OVERVIEW']")
        if diagram is None:
            # Fallback to first diagram
            diagram = mxfile.find(".//diagram")
        
        if diagram is not None:
            # Update diagram name
            diagram.set("name", _stringify(view.get("label") or view_id))
            
            # Find the root and layer structure
            graph_model = diagram.find("mxGraphModel")
            root = graph_model.find("root") if graph_model is not None else None
            
            if root is not None:
                # Find layer cells
                layers = {
                    "LAYER:DEVICES": root.find(".//mxCell[@id='LAYER:DEVICES']"),
                    "LAYER:PORTS": root.find(".//mxCell[@id='LAYER:PORTS']"),
                    "LAYER:WAYPOINTS": root.find(".//mxCell[@id='LAYER:WAYPOINTS']"),
                    "LAYER:EDGES": root.find(".//mxCell[@id='LAYER:EDGES']"),
                    "LAYER:DIMENSIONS": root.find(".//mxCell[@id='LAYER:DIMENSIONS']"),
                    "LAYER:REFERENCE": root.find(".//mxCell[@id='LAYER:REFERENCE']"),
                }
                
                python_layers = {
                    "LAYER:DEVICES",
                    "LAYER:PORTS",
                    "LAYER:WAYPOINTS",
                    "LAYER:EDGES",
                }
                diagram_container = root.find(".//mxCell[@id='DIAGRAM']") or root.find(".//mxCell[@parent='0']")
                for layer_id in python_layers:
                    if layers.get(layer_id) is None:
                        layer_cell = ET.SubElement(
                            root,
                            "mxCell",
                            attrib={
                                "id": layer_id,
                                "value": layer_id.split(":", 1)[-1],
                                "parent": diagram_container.get("id") if diagram_container is not None else "0",
                                "visible": "1",
                            },
                        )
                        layers[layer_id] = layer_cell

                # Make layers visible
                for layer_id, layer_cell in layers.items():
                    if layer_cell is not None:
                        layer_cell.set("visible", "1")
                
                # Add dimensions layer annotations
                dimensions_layer = layers.get("LAYER:DIMENSIONS")
                if dimensions_layer is not None:
                    # Add mm_per_px annotation
                    mm_per_px = layout_config.get("scaling", {}).get("mm_per_px", 0.5)
                    annotation_text = f"Scale: {mm_per_px} mm/px"
                    
                    annotation_cell = ET.SubElement(
                        root,
                        "mxCell",
                        attrib={
                            "id": "annotation-scale",
                            "value": annotation_text,
                            "style": "text;html=1;strokeColor=none;fillColor=none;align=left;",
                            "vertex": "1",
                            "parent": "LAYER:DIMENSIONS"
                        }
                    )
                    ET.SubElement(
                        annotation_cell,
                        "mxGeometry",
                        attrib={"x": "40", "y": "40", "width": "200", "height": "20", "as": "geometry"}
                    )
            else:
                # Template structure invalid, create fresh
                use_template = False
    
    if not use_template or mxfile is None:
        # Create fresh diagram
        mxfile = ET.Element(
            "mxfile",
            attrib={
                "host": "app.diagrams.net",
                "type": "device",
            },
        )

        diagram_name = _stringify(view.get("label") or view_id)
        diagram = ET.SubElement(
            mxfile,
            "diagram",
            attrib={
                "id": _stringify(view_id),
                "name": diagram_name,
            },
        )

        canvas_width = layout_config.get("canvas", {}).get("width", 1600)
        canvas_height = layout_config.get("canvas", {}).get("height", 1200)
        
        graph_model = ET.SubElement(
            diagram,
            "mxGraphModel",
            attrib={
                "dx": "1000",
                "dy": "1000",
                "grid": "1",
                "gridSize": "10",
                "guides": "1",
                "tooltips": "1",
                "connect": "1",
                "arrows": "1",
                "fold": "1",
                "page": "1",
                "pageScale": "1",
                "pageWidth": _stringify(canvas_width),
                "pageHeight": _stringify(canvas_height),
                "math": "0",
                "shadow": "0",
            },
        )

        root = ET.SubElement(graph_model, "root")
        ET.SubElement(root, "mxCell", attrib={"id": "0"})
        ET.SubElement(root, "mxCell", attrib={"id": "1", "parent": "0"})
        
        # Create basic layers
        layers = {}
        for layer_id in ["LAYER:DEVICES", "LAYER:PORTS", "LAYER:WAYPOINTS", "LAYER:EDGES"]:
            layer_cell = ET.SubElement(
                root,
                "mxCell",
                attrib={
                    "id": layer_id,
                    "value": layer_id.split(":")[1],
                    "parent": "0",
                    "visible": "1"
                }
            )
            layers[layer_id] = layer_cell

    # Get root element
    diagram = mxfile.find(".//diagram[@id='PAGE:HARNESS_OVERVIEW']") or mxfile.find(".//diagram")
    graph_model = diagram.find("mxGraphModel")
    root = graph_model.find("root")

    # Add nodes to appropriate layers
    for node in nodes:
        node_id = _stringify(node.get("id"))
        if not node_id:
            continue
        ref_type = node.get("ref_type")
        ref_id = node.get("ref_id")

        base_label = _stringify(node.get("label"))
        ref_id_value = _stringify(ref_id)
        template = label_templates.get(ref_type, "{label}")
        value = template.format(label=base_label, ref_id=ref_id_value)
        
        # Determine parent layer
        parent_layer = _get_layer_id_for_ref_type(ref_type, layout_config)
        
        # Build style
        style = _build_node_style(node, styles_config)
        
        attrs: Dict[str, str] = {
            "id": node_id,
            "value": value,
            "style": style,
            "vertex": "1",
            "parent": parent_layer,
        }

        _set_attr(attrs, NODE_ATTR_REF_TYPE, ref_type)
        _set_attr(attrs, NODE_ATTR_REF_ID, ref_id)

        if ref_type == "device_instance":
            _set_attr(attrs, NODE_ATTR_DEVICE_INSTANCE_ID, ref_id)

        symbol_id = None
        props = node.get("properties")
        if isinstance(props, dict):
            symbol_id = props.get("symbol_id")
        if symbol_id is None:
            extensions = node.get("extensions")
            if isinstance(extensions, dict):
                symbol_id = extensions.get("symbol_id")
        _set_attr(attrs, NODE_ATTR_SYMBOL_ID, symbol_id)

        cell = ET.SubElement(root, "mxCell", attrib=attrs)

        # Calculate position (accounting for parent-based waypoints)
        x, y = _calculate_absolute_position(node, nodes)
        
        size = node.get("size") or {}
        width = size.get("width", DEFAULT_NODE_WIDTH)
        height = size.get("height", DEFAULT_NODE_HEIGHT)
        
        geometry_attrs = {
            "x": _stringify(x),
            "y": _stringify(y),
            "width": _stringify(width),
            "height": _stringify(height),
            "as": "geometry",
        }
        rotation = _rotation_from_node(node)
        if rotation is not None:
            geometry_attrs["rotation"] = _stringify(rotation)
        ET.SubElement(cell, "mxGeometry", attrib=geometry_attrs)

    # Add edges to LAYER:EDGES
    for edge in edges:
        edge_id = _stringify(edge.get("id"))
        if not edge_id:
            continue
        
        # Build style based on net signal role
        style = _build_edge_style(edge, styles_config)
        
        attrs = {
            "id": edge_id,
            "value": _stringify(edge.get("label")),
            "style": style,
            "edge": "1",
            "parent": "LAYER:EDGES",
            "source": _stringify(edge.get("source_node_id")),
            "target": _stringify(edge.get("target_node_id")),
        }
        net_id = edge.get("net_id")
        _set_attr(attrs, EDGE_ATTR_NET_ID, net_id)

        cell = ET.SubElement(root, "mxCell", attrib=attrs)
        geom = ET.SubElement(
            cell,
            "mxGeometry",
            attrib={
                "relative": "1",
                "as": "geometry",
            },
        )

        waypoints = edge.get("waypoints") or []
        if waypoints:
            array = ET.SubElement(geom, "Array", attrib={"as": "points"})
            for point in waypoints:
                if not isinstance(point, dict):
                    continue
                x = point.get("x")
                y = point.get("y")
                if x is None or y is None:
                    continue
                ET.SubElement(
                    array,
                    "mxPoint",
                    attrib={
                        "x": _stringify(x),
                        "y": _stringify(y),
                    },
                )

    tree = ET.ElementTree(mxfile)
    try:
        ET.indent(tree, space="  ", level=0)
    except AttributeError:
        pass

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(output_path, encoding="utf-8", xml_declaration=True)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export a view to a draw.io diagram.",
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
        help="View identifier to export.",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="Path to the output .drawio file.",
    )

    args = parser.parse_args(argv)
    export_drawio(args.project_root, args.view_id, args.output, use_template=True)


if __name__ == "__main__":
    main()
