"""
View generation module for automated diagram creation from project netlist.
Implements topology filtering, zone-based layout, and waypoint generation
aligned with Wiring Harness Drawing Standards.
"""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from ...config.paths import DRAWIO_CONFIG_DIR
from ...data_access.library_repo import LibraryRepository
from ...data_access.project_repo import ProjectRepository
from ...data_access.layout_repo import LayoutRepository
from ..utilities.id_helpers import renumber_view_edges


# Type aliases
JsonDict = Dict[str, Any]


class ViewGenerator:
    """
    Generates view JSON structures from project device instances and nets.
    Supports topology filtering and standards-compliant geometric layout.
    """
    
    def __init__(
        self,
        project_repo: ProjectRepository,
        library_repo: LibraryRepository,
        layout_config: Optional[JsonDict] = None,
    ):
        """
        Initialize view generator.
        
        Args:
            project_repo: Repository for device instances and nets
            library_repo: Repository for device type definitions
            layout_config: Optional layout configuration (defaults to diagram_layout.json)
        """
        self.project_repo = project_repo
        self.library_repo = library_repo
        
        # Load layout configuration
        if layout_config is None:
            config_path = DRAWIO_CONFIG_DIR / "diagram_layout.json"
            with open(config_path, "r", encoding="utf-8") as f:
                layout_config = json.load(f)
        
        self.layout_config = layout_config
        self.geometry = layout_config["geometry"]
        self.zone_layout = layout_config["zone_layout"]
        self.waypoint_config = layout_config["waypoint"]
    
    def generate_view(
        self,
        view_id: str,
        view_type: str,
        label: str,
        signal_role_filter: Optional[List[str]] = None,
        electrical_class_filter: Optional[List[str]] = None,
        description: Optional[str] = None,
    ) -> JsonDict:
        """
        Generate a complete view with devices, ports, waypoints, and edges.
        
        Args:
            view_id: Unique identifier for the view
            view_type: Type of view (from layout config view_types)
            label: Human-readable view label
            signal_role_filter: List of signal roles to include (None = all)
            electrical_class_filter: List of electrical classes to include (None = all)
            description: Optional view description
            
        Returns:
            View JSON structure ready to save
        """
        # Load all device instances and nets
        device_instances = self.project_repo.list_device_instances()
        nets = self.project_repo.list_nets()
        
        # Filter nets based on topology filters
        filtered_nets = self._filter_nets(
            nets,
            signal_role_filter,
            electrical_class_filter
        )
        
        # Generate nodes: devices, ports, and waypoints
        nodes = []
        node_lookup = {}  # Maps (device_id, port_id) -> port_node_id
        
        # Group devices by zone for layout
        devices_by_zone = self._group_devices_by_zone(device_instances)
        
        # Generate device and port nodes with zone-based layout
        device_positions = self._calculate_device_positions(devices_by_zone)
        
        for device_id, device_data in device_instances.items():
            device_type_id = device_data["device_type_id"]
            device_type = self.library_repo.get_device_type(device_type_id)
            
            position = device_positions[device_id]
            
            # Create device node
            device_node = self._create_device_node(
                device_id,
                device_data,
                device_type,
                position
            )
            nodes.append(device_node)
            
            # Create port nodes centered in device
            port_nodes = self._create_port_nodes(
                device_id,
                device_type,
                position,
                device_node["size"]
            )
            nodes.extend(port_nodes)
            
            # Track port nodes for waypoint generation
            for port_node in port_nodes:
                port_id = port_node["ref_id"]
                node_lookup[(device_id, port_id)] = port_node["id"]
        
        # Generate waypoints and edges from filtered nets
        waypoint_nodes, edges = self._generate_waypoints_and_edges(
            filtered_nets,
            node_lookup
        )
        nodes.extend(waypoint_nodes)
        
        # Renumber edges to conform to schema (E:0, E:1, E:2, ...)
        edges = renumber_view_edges(edges)
        
        # Construct view structure
        view = {
            "id": view_id,
            "label": label,
            "view_type": view_type,
            "description": description or f"Generated {view_type} view",
            "nodes": nodes,
            "edges": edges,
            "properties": {
                "generated": True
            },
            "extensions": {
                "filters": {
                    "signal_roles": signal_role_filter or [],
                    "electrical_classes": electrical_class_filter or []
                }
            }
        }
        
        return view
    
    def _filter_nets(
        self,
        nets: Dict[str, JsonDict],
        signal_role_filter: Optional[List[str]],
        electrical_class_filter: Optional[List[str]]
    ) -> Dict[str, JsonDict]:
        """Filter nets by signal role and electrical class."""
        if not signal_role_filter and not electrical_class_filter:
            return nets  # No filtering
        
        filtered = {}
        for net_id, net_data in nets.items():
            signal_role = net_data.get("signal_role")
            electrical_class = net_data.get("electrical_class")
            
            # Include if matches any filter criteria
            include = False
            if signal_role_filter and signal_role in signal_role_filter:
                include = True
            if electrical_class_filter and electrical_class in electrical_class_filter:
                include = True
            
            if include or (not signal_role_filter and not electrical_class_filter):
                filtered[net_id] = net_data
        
        return filtered
    
    def _group_devices_by_zone(
        self,
        device_instances: Dict[str, JsonDict]
    ) -> Dict[str, List[Tuple[str, JsonDict]]]:
        """Group devices by location.zone for left-to-right layout."""
        devices_by_zone = defaultdict(list)
        
        for device_id, device_data in device_instances.items():
            zone = device_data.get("location", {}).get("zone", "default")
            devices_by_zone[zone].append((device_id, device_data))
        
        return dict(devices_by_zone)
    
    def _calculate_device_positions(
        self,
        devices_by_zone: Dict[str, List[Tuple[str, JsonDict]]]
    ) -> Dict[str, Dict[str, float]]:
        """
        Calculate device positions using zone-based left-to-right layout.
        Zones are arranged horizontally with equal spacing.
        """
        positions = {}
        
        zone_spacing = self.zone_layout["zone_spacing"]
        device_spacing = self.zone_layout["device_spacing_within_zone"]
        start_x = self.zone_layout["start_x"]
        start_y = self.zone_layout["start_y"]
        
        # Sort zones for consistent left-to-right ordering
        sorted_zones = sorted(devices_by_zone.keys())
        
        current_x = start_x
        
        for zone in sorted_zones:
            devices = devices_by_zone[zone]
            current_y = start_y
            
            for device_id, device_data in devices:
                positions[device_id] = {
                    "x": current_x,
                    "y": current_y
                }
                current_y += device_spacing
            
            # Move to next zone
            current_x += zone_spacing
        
        return positions
    
    def _create_device_node(
        self,
        device_id: str,
        device_data: JsonDict,
        device_type: JsonDict,
        position: Dict[str, float]
    ) -> JsonDict:
        """Create a ViewNode for a device instance."""
        # Calculate device size based on port count
        port_count = len(device_type.get("ports", []))
        size = self._calculate_device_size(port_count)
        
        node = {
            "id": device_id,  # Use device_id directly (already has D: prefix)
            "label": device_data.get("label", device_id),
            "ref_type": "device_instance",
            "ref_id": device_id,
            "position": position,
            "size": size,
            "properties": {
                "device_type_id": device_data["device_type_id"],
                "reference_designator": device_data.get("reference_designator", "")
            },
            "extensions": {}
        }
        
        return node
    
    def _calculate_device_size(self, port_count: int) -> Dict[str, float]:
        """
        Calculate device size based on port count and geometry standards.
        Ports are arranged in rows of 6, stacked vertically.
        """
        port_size = self.geometry["port_size"]
        port_spacing = self.geometry["port_spacing"]
        ports_per_row = self.geometry["ports_per_row"]
        margin_x = self.geometry["device_margin_x"]
        margin_y = self.geometry["device_margin_y"]
        
        # Calculate dimensions
        cols = min(port_count, ports_per_row)
        rows = (port_count + ports_per_row - 1) // ports_per_row  # Ceiling division
        
        width = (cols * port_size) + ((cols - 1) * port_spacing) + (2 * margin_x)
        height = (rows * port_size) + ((rows - 1) * port_spacing) + (2 * margin_y)
        
        # Minimum size
        width = max(width, 80)
        height = max(height, 60)
        
        return {"width": width, "height": height}
    
    def _create_port_nodes(
        self,
        device_id: str,
        device_type: JsonDict,
        device_position: Dict[str, float],
        device_size: Dict[str, float]
    ) -> List[JsonDict]:
        """
        Create ViewNodes for ports, centered in device bounds.
        Ports arranged in rows of 6, stacked vertically.
        """
        port_nodes = []
        
        port_size = self.geometry["port_size"]
        port_spacing = self.geometry["port_spacing"]
        ports_per_row = self.geometry["ports_per_row"]
        
        ports = device_type.get("ports", [])
        
        for idx, port in enumerate(ports):
            # Calculate grid position
            col = idx % ports_per_row
            row = idx // ports_per_row
            
            # Calculate centered position within device
            total_cols = min(len(ports) - (row * ports_per_row), ports_per_row)
            row_width = (total_cols * port_size) + ((total_cols - 1) * port_spacing)
            
            offset_x = (device_size["width"] - row_width) / 2 + (col * (port_size + port_spacing))
            offset_y = (device_size["height"] / 2) - ((port_size / 2) + (row * (port_size + port_spacing)))
            
            # Create unique port ID: P:DeviceID_PortID (strip D: prefix from device_id)
            device_suffix = device_id.replace('D:', '')
            port_suffix = port['id'].replace('P:', '')
            unique_port_id = f"P:{device_suffix}_{port_suffix}"
            
            port_node = {
                "id": unique_port_id,
                "label": port.get("label", port["id"]),
                "ref_type": "port",
                "ref_id": port["id"],
                "position": {
                    "x": device_position["x"] + offset_x,
                    "y": device_position["y"] + offset_y
                },
                "size": {
                    "width": port_size,
                    "height": port_size
                },
                "properties": {
                    "device_id": device_id,
                    "port_id": port["id"],
                    "gender": port.get("gender", "female"),
                    "direction": port.get("direction", "other")
                },
                "extensions": {}
            }
            
            port_nodes.append(port_node)
        
        return port_nodes
    
    def _generate_waypoints_and_edges(
        self,
        nets: Dict[str, JsonDict],
        node_lookup: Dict[Tuple[str, str], str]
    ) -> Tuple[List[JsonDict], List[JsonDict]]:
        """
        Generate waypoint nodes and edges from nets.
        One waypoint per net-port connection, overlaid at port center.
        Edges connect waypoint-to-waypoint only.
        """
        waypoint_nodes = []
        edges = []
        
        for net_id, net_data in nets.items():
            connections = net_data.get("connections", [])
            
            if len(connections) < 2:
                continue  # Skip nets with fewer than 2 connections
            
            # Create waypoints for each connection point
            waypoint_ids = []
            
            for conn in connections:
                device_id = conn["device_instance_id"]
                port_id = conn["port_id"]
                
                # Look up parent port node
                port_node_id = node_lookup.get((device_id, port_id))
                
                if port_node_id is None:
                    continue  # Skip if port node not found
                
                # Create unique waypoint ID: WP:NetID_DeviceID_PortID
                # Strip ID prefixes (W:, D:, P:) to avoid multiple colons in the final ID
                net_suffix = net_id.replace('W:', '')
                device_suffix = device_id.replace('D:', '')
                port_suffix = port_id.replace('P:', '')
                # Use underscore separators for consistency with port/pin convention
                waypoint_id = f"WP:{net_suffix}_{device_suffix}_{port_suffix}"
                
                waypoint_node = {
                    "id": waypoint_id,
                    "label": f"WP:{net_id}",
                    "ref_type": "waypoint",
                    "ref_id": net_id,
                    "position": {"x": 0, "y": 0},  # Placeholder, calculated from parent
                    "size": {
                        "width": self.waypoint_config["size"],
                        "height": self.waypoint_config["size"]
                    },
                    "properties": {
                        "parent_port_node_id": port_node_id,
                        "net_id": net_id,
                        "device_id": device_id,
                        "port_id": port_id
                    },
                    "extensions": {
                        "relative_offset": self.waypoint_config["relative_offset"]
                    }
                }
                
                waypoint_nodes.append(waypoint_node)
                waypoint_ids.append(waypoint_id)
            
            # Create edges connecting waypoints in sequence
            for i in range(len(waypoint_ids) - 1):
                edge_id = f"edge-{net_id}-{i}"
                
                edge = {
                    "id": edge_id,
                    "source_node_id": waypoint_ids[i],
                    "target_node_id": waypoint_ids[i + 1],
                    "net_id": net_id,
                    "waypoints": [],
                    "properties": {
                        "signal_role": net_data.get("signal_role"),
                        "electrical_class": net_data.get("electrical_class")
                    },
                    "extensions": {}
                }
                
                edges.append(edge)
        
        return waypoint_nodes, edges


def generate_view_from_config(
    project_name: str,
    view_type_key: str,
    view_id: Optional[str] = None,
    save: bool = True
) -> JsonDict:
    """
    Generate a view from predefined view type configuration.
    
    Args:
        project_name: Name of the project (folder name)
        view_type_key: Key from diagram_layout.json view_types
        view_id: Optional custom view ID (default: auto-generated)
        save: Whether to save the view to disk
        
    Returns:
        Generated view JSON
    """
    # Load configuration
    config_path = DRAWIO_CONFIG_DIR / "diagram_layout.json"
    with open(config_path, "r", encoding="utf-8") as f:
        layout_config = json.load(f)
    
    view_types = layout_config.get("view_types", {})
    
    if view_type_key not in view_types:
        raise ValueError(f"Unknown view type: {view_type_key}. Available: {list(view_types.keys())}")
    
    view_type_config = view_types[view_type_key]
    
    # Initialize repositories
    from ...config.paths import PROJECTS_DIR
    project_root = PROJECTS_DIR / project_name
    
    # Disable validation to avoid schema URL resolution issues
    project_repo = ProjectRepository(root_dir=project_root, validate_on_load=False, validate_on_save=False)
    
    # Use project library if it exists, otherwise fall back to main library
    project_library_root = project_root / "library"
    if project_library_root.exists():
        # Project libraries may or may not have a 'data' subdirectory
        # Check for data/ subfolder first, otherwise use library root directly
        project_data_dir = project_library_root / "data"
        if project_data_dir.exists():
            library_root_dir = project_data_dir
        else:
            library_root_dir = project_library_root
        
        library_repo = LibraryRepository(
            root_dir=library_root_dir,
            schema_dir=project_library_root / "schemas",
            validate_on_load=False,
            validate_on_save=False
        )
    else:
        library_repo = LibraryRepository(validate_on_load=False, validate_on_save=False)
    
    layout_repo = LayoutRepository(root_dir=project_root, validate_on_load=False, validate_on_save=False)
    
    # Generate view
    generator = ViewGenerator(project_repo, library_repo, layout_config)
    
    view_id = view_id or f"view-{view_type_key}"
    
    view = generator.generate_view(
        view_id=view_id,
        view_type=view_type_key,
        label=view_type_config["label"],
        signal_role_filter=view_type_config["filters"].get("signal_roles") or None,
        electrical_class_filter=view_type_config["filters"].get("electrical_classes") or None,
        description=view_type_config["description"]
    )
    
    # Save if requested
    if save:
        layout_repo.save_view(view)
        print(f"✓ View saved: {view_id}.json in {project_name}/views/")
    
    return view
