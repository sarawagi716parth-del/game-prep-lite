# GamePrep Lite

One-click Godot 4.7, Unreal Engine 5.9, and Unity 6 asset auditor and prep extension for Blender 5.2 LTS and 5.3.

## Features (N-Panel -> `GamePrep`)

1. **Audit Selected** (`gameprep.audit_selected`)
   Checks selected meshes for non-manifold edges, unapplied scale/rotation, generic Blender names (`Cube.001`, `Cylinder.002`, etc.), missing UV maps, and triangle count.
2. **Fix Transforms & Pivot** (`gameprep.fix_transforms_pivot`)
   Applies rotation and scale cleanly and snaps each object's origin to its world-space bounding-box bottom center `(x_mid, y_mid, z_min)` without shifting visual geometry.
3. **Batch Rename (snake_case)** (`gameprep.batch_rename_agent_safe`)
   Renames selected meshes and their datablocks to strict AI-agent-readable `snake_case` (`<prefix>_<clean_name>_lod0`).
4. **Export Preset** (`gameprep.export_preset`)
   Exports selected meshes using native Blender exporters:
   - `GODOT_47`: `.glb` (Y-up, applied modifiers, selected objects)
   - `UE_59`: `.fbx` (`-Y` Forward, `Z` Up, `FBX_SCALE_ALL`, `FACE` smoothing)
   - `UNITY_6`: `.fbx` (`-Z` Forward, `Y` Up, `FBX_SCALE_UNITS`, unit scale)

## Privacy & Compatibility

- Strictly offline-only (zero network permissions, zero bundled binaries).
- Compatible with Blender 5.2 LTS and Blender 5.3.
- Licensed under GPL-3.0-or-later.
