"""
One-Time ID Migration Script

Migrates all existing JSON files from old ID format to new prefixed format:
- Device types: dt-1 -> D:dt-1
- Connector types: <id> -> C:<id>
- Ports: P1 -> P:1
- Pins: 1 -> X:1
- Device instances: <id> -> D:<id>
- Nets: <id> -> W:<id>
- Views: <id> -> VIEW:<id>
- View nodes: device-1 -> D:device-1, etc.
- View edges: edge-1 -> E:1

This script should be run ONCE, then deleted.
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Tuple

from ...config.paths import path_config
from ..utilities.id_helpers import (
    ensure_device_type_id,
    ensure_connector_type_id,
    ensure_net_id,
    ensure_view_id,
    renumber_ports,
    renumber_pins,
    renumber_view_edges,
    generate_waypoint_id
)


class IDMigrator:
    """Handles migration of all IDs to new prefix format."""
    
    def __init__(self):
        """Initialize migrator with path configuration."""
        config = path_config()
        self.paths = {
            'library_data_dir': config.library_data_dir,
            'project_root': config.project_root
        }
        self.id_mappings = {}  # Old ID -> New ID mappings for reference updates
        self.stats = {
            'device_types': 0,
            'connector_types': 0,
            'device_instances': 0,
            'nets': 0,
            'views': 0,
            'total_files': 0,
            'errors': []
        }
    
    def migrate_all(self) -> Dict[str, Any]:
        """
        Run complete migration on library and all projects.
        
        Returns:
            Migration statistics and any errors
        """
        print("Starting ID migration...")
        print("=" * 60)
        
        # Migrate library
        print("\n1. Migrating library device types...")
        self._migrate_device_types()
        
        print("\n2. Migrating library connector types...")
        self._migrate_connector_types()
        
        # Migrate all projects
        print("\n3. Migrating projects...")
        self._migrate_projects()
        
        print("\n" + "=" * 60)
        print("Migration complete!")
        print(f"Total files migrated: {self.stats['total_files']}")
        print(f"  - Device types: {self.stats['device_types']}")
        print(f"  - Connector types: {self.stats['connector_types']}")
        print(f"  - Device instances: {self.stats['device_instances']}")
        print(f"  - Nets: {self.stats['nets']}")
        print(f"  - Views: {self.stats['views']}")
        
        if self.stats['errors']:
            print(f"\nErrors encountered: {len(self.stats['errors'])}")
            for error in self.stats['errors']:
                print(f"  - {error}")
        
        return self.stats
    
    def _migrate_device_types(self):
        """Migrate all device type JSON files."""
        device_types_dir = self.paths['library_data_dir'] / 'device_types'
        
        if not device_types_dir.exists():
            return
        
        for json_file in device_types_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Migrate device type ID
                old_id = data['id']
                new_id = ensure_device_type_id(old_id)
                data['id'] = new_id
                self.id_mappings[old_id] = new_id
                
                # Renumber ports and pins
                if 'ports' in data:
                    data['ports'] = renumber_ports(data['ports'])
                    
                    for port in data['ports']:
                        if 'pins' in port:
                            port['pins'] = renumber_pins(port['pins'])
                        
                        # Migrate connector_type_id reference
                        if 'connector_type_id' in port:
                            old_connector_id = port['connector_type_id']
                            new_connector_id = ensure_connector_type_id(old_connector_id)
                            port['connector_type_id'] = new_connector_id
                            self.id_mappings[old_connector_id] = new_connector_id
                
                # Write updated data
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                self.stats['device_types'] += 1
                self.stats['total_files'] += 1
                print(f"  ✓ {json_file.name}: {old_id} -> {new_id}")
                
            except Exception as e:
                error_msg = f"Error migrating {json_file.name}: {str(e)}"
                self.stats['errors'].append(error_msg)
                print(f"  ✗ {error_msg}")
    
    def _migrate_connector_types(self):
        """Migrate all connector type JSON files."""
        connector_types_dir = self.paths['library_data_dir'] / 'connector_types'
        
        if not connector_types_dir.exists():
            return
        
        for json_file in connector_types_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Migrate connector type ID
                old_id = data['id']
                new_id = ensure_connector_type_id(old_id)
                data['id'] = new_id
                self.id_mappings[old_id] = new_id
                
                # Write updated data
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                self.stats['connector_types'] += 1
                self.stats['total_files'] += 1
                print(f"  ✓ {json_file.name}: {old_id} -> {new_id}")
                
            except Exception as e:
                error_msg = f"Error migrating {json_file.name}: {str(e)}"
                self.stats['errors'].append(error_msg)
                print(f"  ✗ {error_msg}")
    
    def _migrate_projects(self):
        """Migrate all projects."""
        projects_dir = self.paths['project_root']
        
        if not projects_dir.exists():
            return
        
        # Find all project directories
        for project_dir in projects_dir.iterdir():
            if not project_dir.is_dir():
                continue
            
            # Skip if no device_instances or nets directories
            if not (project_dir / 'device_instances').exists():
                continue
            
            print(f"\n   Project: {project_dir.name}")
            
            # Migrate device instances
            self._migrate_device_instances(project_dir)
            
            # Migrate nets
            self._migrate_nets(project_dir)
            
            # Migrate views
            self._migrate_views(project_dir)
    
    def _migrate_device_instances(self, project_dir: Path):
        """Migrate device instances in a project."""
        instances_dir = project_dir / 'device_instances'
        
        if not instances_dir.exists():
            return
        
        for json_file in instances_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Migrate device instance ID
                old_id = data['id']
                new_id = ensure_device_type_id(old_id)  # Use D: prefix
                data['id'] = new_id
                self.id_mappings[old_id] = new_id
                
                # Migrate device_type_id reference
                if 'device_type_id' in data:
                    old_type_id = data['device_type_id']
                    new_type_id = ensure_device_type_id(old_type_id)
                    data['device_type_id'] = new_type_id
                    self.id_mappings[old_type_id] = new_type_id
                
                # Write updated data
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                self.stats['device_instances'] += 1
                self.stats['total_files'] += 1
                
            except Exception as e:
                error_msg = f"Error migrating {json_file.name}: {str(e)}"
                self.stats['errors'].append(error_msg)
    
    def _migrate_nets(self, project_dir: Path):
        """Migrate nets in a project."""
        nets_dir = project_dir / 'nets'
        
        if not nets_dir.exists():
            return
        
        for json_file in nets_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Migrate net ID
                old_id = data['id']
                new_id = ensure_net_id(old_id)
                data['id'] = new_id
                self.id_mappings[old_id] = new_id
                
                # Migrate connection references
                if 'connections' in data:
                    for conn in data['connections']:
                        # Update device_instance_id
                        if 'device_instance_id' in conn:
                            old_instance_id = conn['device_instance_id']
                            conn['device_instance_id'] = self.id_mappings.get(
                                old_instance_id, 
                                ensure_device_type_id(old_instance_id)
                            )
                        
                        # Update port_id (P:1 format)
                        if 'port_id' in conn:
                            old_port_id = conn['port_id']
                            # Extract number from P1, P2, etc.
                            match = re.match(r'P(\d+)', old_port_id)
                            if match:
                                conn['port_id'] = f"P:{match.group(1)}"
                            elif not old_port_id.startswith('P:'):
                                conn['port_id'] = f"P:{old_port_id}"
                        
                        # Update pin_id (X:1 format)
                        if 'pin_id' in conn:
                            old_pin_id = conn['pin_id']
                            # Extract number if it's just a number or X1, X2, etc.
                            if old_pin_id.isdigit():
                                conn['pin_id'] = f"X:{old_pin_id}"
                            else:
                                match = re.match(r'X?(\d+)', old_pin_id)
                                if match:
                                    conn['pin_id'] = f"X:{match.group(1)}"
                                elif not old_pin_id.startswith('X:'):
                                    conn['pin_id'] = f"X:{old_pin_id}"
                
                # Write updated data
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                self.stats['nets'] += 1
                self.stats['total_files'] += 1
                
            except Exception as e:
                error_msg = f"Error migrating {json_file.name}: {str(e)}"
                self.stats['errors'].append(error_msg)
    
    def _migrate_views(self, project_dir: Path):
        """Migrate views in a project."""
        views_dir = project_dir / 'views'
        
        if not views_dir.exists():
            return
        
        for json_file in views_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Migrate view ID
                old_id = data['id']
                new_id = ensure_view_id(old_id)
                data['id'] = new_id
                self.id_mappings[old_id] = new_id
                
                # Migrate nodes
                if 'nodes' in data:
                    waypoint_counter = 1
                    for node in data['nodes']:
                        old_node_id = node['id']
                        
                        # Determine node type and assign appropriate prefix
                        ref_type = node.get('ref_type', 'other')
                        
                        if ref_type == 'waypoint':
                            # Generate globally unique waypoint ID
                            node['id'] = generate_waypoint_id(new_id, waypoint_counter)
                            waypoint_counter += 1
                        elif ref_type == 'device_instance':
                            # Device instance node
                            node['id'] = self.id_mappings.get(old_node_id, ensure_device_type_id(old_node_id))
                        elif ref_type in ['port', 'pin']:
                            # Port/pin nodes - ensure P: prefix
                            if not old_node_id.startswith('P:'):
                                match = re.match(r'.*-P(\d+)', old_node_id)
                                if match:
                                    node['id'] = f"P:{match.group(1)}"
                                else:
                                    node['id'] = ensure_device_type_id(old_node_id)
                        else:
                            # Other node types - use D: prefix as fallback
                            node['id'] = ensure_device_type_id(old_node_id)
                        
                        # Update ref_id if present
                        if 'ref_id' in node:
                            old_ref_id = node['ref_id']
                            node['ref_id'] = self.id_mappings.get(
                                old_ref_id,
                                ensure_device_type_id(old_ref_id)
                            )
                
                # Migrate edges
                if 'edges' in data:
                    data['edges'] = renumber_view_edges(data['edges'])
                    
                    for edge in data['edges']:
                        # Update net_id reference
                        if 'net_id' in edge:
                            old_net_id = edge['net_id']
                            edge['net_id'] = self.id_mappings.get(
                                old_net_id,
                                ensure_net_id(old_net_id)
                            )
                
                # Write updated data
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                self.stats['views'] += 1
                self.stats['total_files'] += 1
                
            except Exception as e:
                error_msg = f"Error migrating {json_file.name}: {str(e)}"
                self.stats['errors'].append(error_msg)


def run_migration():
    """Main migration entry point."""
    migrator = IDMigrator()
    stats = migrator.migrate_all()
    
    print("\n" + "=" * 60)
    print("Migration completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Validate all JSON files: racecar-wiring validate")
    print("2. Test functionality with migrated data")
    print("3. Delete this migration script (migrate_ids.py)")
    print("\n" + "=" * 60)
    
    return stats


if __name__ == '__main__':
    run_migration()
