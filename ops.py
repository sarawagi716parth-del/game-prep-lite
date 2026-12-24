"""Deterministic operators for GamePrep Lite."""

from __future__ import annotations

from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from . import audit

PRESET_ITEMS = [
    ("GODOT_47", "Godot 4.7 (.glb)", "glTF 2.0 binary, Y-up, applied modifiers"),
    ("UE_59", "UE 5.9 (.fbx)", "FBX, -Y Forward, Z Up, FBX_SCALE_ALL, FACE smoothing"),
    ("UNITY_6", "Unity 6 (.fbx)", "FBX, -Z Forward, Y Up, FBX_SCALE_UNITS, unit scale"),
]


def _selected_meshes(context: bpy.types.Context) -> list[bpy.types.Object]:
    return [obj for obj in context.selected_objects if obj.type == "MESH"]


def _apply_rot_scale_and_snap_pivot(obj: bpy.types.Object) -> None:
    """Apply rotation/scale and move origin to world bbox bottom center."""
    if obj.library is not None or obj.data.library is not None:
        return
    if obj.data.users > 1:
        obj.data = obj.data.copy()

    target_world = audit.get_world_bbox_bottom_center(obj)
    rel_mat = Matrix.Translation(-target_world) @ obj.matrix_world.copy()
    obj.data.transform(rel_mat)
    obj.data.update()

    if obj.parent is not None:
        obj.matrix_world = Matrix.Translation(target_world)
    else:
        obj.location = Vector(target_world)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)


def _export_filename(objs: list[bpy.types.Object], ext: str) -> str:
    return f"{objs[0].name if len(objs) == 1 else 'gameprep_batch'}.{ext}"


class GAMEPREP_OT_audit_selected(bpy.types.Operator):
    """Audit selected meshes for manifoldness, transforms, naming, UVs, and tris."""

    bl_idname = "gameprep.audit_selected"
    bl_label = "Audit Selected"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        return bool(_selected_meshes(context))

    def execute(self, context: bpy.types.Context) -> set[str]:
        meshes = _selected_meshes(context)
        if not meshes:
            return {"CANCELLED"}
        results = context.scene.gameprep_audit_results
        results.clear()
        failed_count = 0
        for obj in meshes:
            rep = audit.audit_object(obj)
            item = results.add()
            for key, val in rep.items():
                setattr(item, key, val)
            if not item.passed:
                failed_count += 1
        level = {"INFO"} if failed_count == 0 else {"WARNING"}
        msg = f"Audited {len(meshes)} mesh(es): {len(meshes) - failed_count} pass, {failed_count} fail."
        context.scene.gameprep_settings.last_status = msg
        self.report(level, msg)
        return {"FINISHED"}


class GAMEPREP_OT_fix_transforms_pivot(bpy.types.Operator):
    """Apply rotation/scale and snap origin to world bbox bottom center."""

    bl_idname = "gameprep.fix_transforms_pivot"
    bl_label = "Fix Transforms & Pivot"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        return bool(_selected_meshes(context))

    def execute(self, context: bpy.types.Context) -> set[str]:
        meshes = _selected_meshes(context)
        if not meshes:
            return {"CANCELLED"}
        for obj in meshes:
            _apply_rot_scale_and_snap_pivot(obj)
        context.view_layer.update()
        msg = f"Fixed transforms & pivot on {len(meshes)} mesh(es)."
        context.scene.gameprep_settings.last_status = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class GAMEPREP_OT_batch_rename_agent_safe(bpy.types.Operator):
    """Rename selected meshes and datablocks to strict AI-agent-safe snake_case."""

    bl_idname = "gameprep.batch_rename_agent_safe"
    bl_label = "Batch Rename (snake_case)"
    bl_options = {"REGISTER", "UNDO"}

    prefix: bpy.props.StringProperty(name="Prefix", default="")

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        return bool(_selected_meshes(context))

    def execute(self, context: bpy.types.Context) -> set[str]:
        meshes = _selected_meshes(context)
        if not meshes:
            return {"CANCELLED"}
        raw_prefix = self.prefix or context.scene.gameprep_settings.rename_prefix or "prop"
        used_names: set[str] = set()
        for idx, obj in enumerate(meshes, start=1):
            candidate = audit.to_agent_safe_name(obj.name, prefix=raw_prefix, index=idx)
            final_name = candidate
            suffix = 2
            while final_name in used_names:
                final_name = f"{candidate.removesuffix('_lod0')}_{suffix:02d}_lod0"
                suffix += 1
            used_names.add(final_name)
            obj.name = final_name
            if obj.data is not None and obj.data.library is None:
                obj.data.name = final_name
        msg = f"Renamed {len(meshes)} mesh(es) to snake_case."
        context.scene.gameprep_settings.last_status = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class GAMEPREP_OT_export_preset(bpy.types.Operator):
    """Export selected meshes using an engine-specific preset."""

    bl_idname = "gameprep.export_preset"
    bl_label = "Export Preset"
    bl_options = {"REGISTER"}

    preset: bpy.props.EnumProperty(name="Preset", items=PRESET_ITEMS, default="GODOT_47")
    output_dir: bpy.props.StringProperty(name="Output Folder", subtype="DIR_PATH", default="")

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        return bool(_selected_meshes(context))

    def execute(self, context: bpy.types.Context) -> set[str]:
        meshes = _selected_meshes(context)
        if not meshes:
            return {"CANCELLED"}
        raw_dir = self.output_dir or context.scene.gameprep_settings.output_dir
        if not raw_dir:
            self.report({"ERROR"}, "Set an export folder before exporting.")
            return {"CANCELLED"}
        out_dir = Path(bpy.path.abspath(raw_dir)).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        chosen = self.preset or context.scene.gameprep_settings.export_preset
        if chosen == "GODOT_47":
            target = out_dir / _export_filename(meshes, "glb")
            bpy.ops.export_scene.gltf(
                filepath=str(target), export_format="GLB",
                use_selection=True, export_yup=True, export_apply=True,
            )
        elif chosen == "UE_59":
            target = out_dir / _export_filename(meshes, "fbx")
            bpy.ops.export_scene.fbx(
                filepath=str(target), use_selection=True,
                axis_forward="-Y", axis_up="Z", apply_scale_options="FBX_SCALE_ALL",
                mesh_smooth_type="FACE", bake_space_transform=False,
            )
        elif chosen == "UNITY_6":
            target = out_dir / _export_filename(meshes, "fbx")
            bpy.ops.export_scene.fbx(
                filepath=str(target), use_selection=True,
                axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_UNITS",
                apply_unit_scale=True, bake_space_transform=False,
            )
        else:
            self.report({"ERROR"}, f"Unsupported preset: {chosen}")
            return {"CANCELLED"}
        msg = f"Exported {chosen} -> {target.name}"
        context.scene.gameprep_settings.last_status = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


CLASSES = (
    GAMEPREP_OT_audit_selected,
    GAMEPREP_OT_fix_transforms_pivot,
    GAMEPREP_OT_batch_rename_agent_safe,
    GAMEPREP_OT_export_preset,
)
