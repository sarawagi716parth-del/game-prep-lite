"""Audit helpers, naming rules, and scene properties for GamePrep Lite."""

from __future__ import annotations

import re

import bmesh
import bpy
from mathutils import Vector

_GENERIC_NAME_RE = re.compile(
    r"^(cube|cylinder|sphere|icosphere|plane|cone|torus|circle|grid|monkey|suzanne|mesh)(\.\d+)?$",
    re.IGNORECASE,
)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_SCALE_EPS = 1e-4
_ROT_EPS = 1e-4


def is_generic_name(name: str) -> bool:
    """Return True if an object name matches default Blender primitive naming."""
    return bool(_GENERIC_NAME_RE.match(name.strip()))


def to_agent_safe_name(name: str, prefix: str = "prop", index: int | None = None) -> str:
    """Convert any object name to strict snake_case: <prefix>_<clean>_lod0."""
    clean_prefix = _NON_ALNUM_RE.sub("_", prefix.lower()).strip("_") or "prop"
    stem = re.sub(r"\.\d+$", "", name.strip())
    stem = re.sub(r"_lod\d+$", "", stem, flags=re.IGNORECASE)
    if is_generic_name(stem):
        clean_stem = f"asset_{index:02d}" if index is not None else "asset"
    else:
        clean_stem = _NON_ALNUM_RE.sub("_", stem.lower()).strip("_")
        if clean_prefix and clean_stem.startswith(f"{clean_prefix}_"):
            clean_stem = clean_stem[len(clean_prefix) + 1 :]
        if not clean_stem:
            clean_stem = f"asset_{index:02d}" if index is not None else "asset"
    return f"{clean_prefix}_{clean_stem}_lod0"


def has_unapplied_scale(obj: bpy.types.Object) -> bool:
    """Return True when object scale deviates from (1, 1, 1)."""
    return any(abs(component - 1.0) > _SCALE_EPS for component in obj.scale)


def has_unapplied_rotation(obj: bpy.types.Object) -> bool:
    """Return True when object world rotation deviates from identity."""
    quat = obj.matrix_world.to_quaternion()
    return abs(1.0 - abs(quat.w)) > _ROT_EPS


def get_world_bbox_bottom_center(obj: bpy.types.Object) -> Vector:
    """Compute world-space bounding-box bottom center (x_mid, y_mid, z_min)."""
    mesh = obj.data
    if isinstance(mesh, bpy.types.Mesh) and len(mesh.vertices) > 0:
        world_pts = [obj.matrix_world @ v.co for v in mesh.vertices]
    else:
        world_pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [p.x for p in world_pts]
    ys = [p.y for p in world_pts]
    zs = [p.z for p in world_pts]
    return Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, min(zs)))


def count_non_manifold_and_tris(obj: bpy.types.Object) -> tuple[int, int]:
    """Count non-manifold edges and triangles for a mesh object using bmesh."""
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        non_manifold = sum(1 for edge in bm.edges if not edge.is_manifold)
        tris = sum(max(0, len(face.verts) - 2) for face in bm.faces)
        return non_manifold, tris
    finally:
        bm.free()


def audit_object(obj: bpy.types.Object) -> dict[str, object]:
    """Run deterministic game-readiness checks on a single mesh object."""
    non_manifold, tris = count_non_manifold_and_tris(obj)
    bad_scale = has_unapplied_scale(obj)
    bad_rot = has_unapplied_rotation(obj)
    generic = is_generic_name(obj.name)
    missing_uv = len(obj.data.uv_layers) == 0

    issues: list[str] = []
    if non_manifold > 0:
        issues.append(f"{non_manifold} non-manifold")
    if bad_scale:
        issues.append("scale")
    if bad_rot:
        issues.append("rotation")
    if generic:
        issues.append("name")
    if missing_uv:
        issues.append("uv")

    passed = len(issues) == 0
    return {
        "object_name": obj.name,
        "non_manifold_edges": non_manifold,
        "has_unapplied_scale": bad_scale,
        "has_unapplied_rotation": bad_rot,
        "has_generic_name": generic,
        "missing_uv": missing_uv,
        "triangle_count": tris,
        "passed": passed,
        "summary": "OK" if passed else ", ".join(issues),
    }


class GamePrepAuditItem(bpy.types.PropertyGroup):
    """Per-object audit entry stored on the scene."""

    object_name: bpy.props.StringProperty(name="Object", default="")
    non_manifold_edges: bpy.props.IntProperty(name="Non-Manifold Edges", default=0)
    has_unapplied_scale: bpy.props.BoolProperty(name="Unapplied Scale", default=False)
    has_unapplied_rotation: bpy.props.BoolProperty(name="Unapplied Rotation", default=False)
    has_generic_name: bpy.props.BoolProperty(name="Generic Name", default=False)
    missing_uv: bpy.props.BoolProperty(name="Missing UV", default=False)
    triangle_count: bpy.props.IntProperty(name="Triangles", default=0)
    passed: bpy.props.BoolProperty(name="Passed", default=False)
    summary: bpy.props.StringProperty(name="Summary", default="")


class GamePrepSettings(bpy.types.PropertyGroup):
    """Scene-level settings for GamePrep Lite."""

    rename_prefix: bpy.props.StringProperty(
        name="Prefix",
        description="Prefix applied during agent-safe snake_case renaming",
        default="prop",
    )
    output_dir: bpy.props.StringProperty(
        name="Export Folder",
        description="Destination folder for engine export presets",
        subtype="DIR_PATH",
        default="",
    )
    export_preset: bpy.props.EnumProperty(
        name="Preset",
        description="Target game engine export preset",
        items=[
            ("GODOT_47", "Godot 4.7 (.glb)", "glTF 2.0 binary, Y-up, applied modifiers"),
            ("UE_59", "UE 5.9 (.fbx)", "FBX, -Y Forward, Z Up, FBX_SCALE_ALL, FACE smoothing"),
            ("UNITY_6", "Unity 6 (.fbx)", "FBX, -Z Forward, Y Up, FBX_SCALE_UNITS, unit scale"),
        ],
        default="GODOT_47",
    )
    last_status: bpy.props.StringProperty(
        name="Status",
        description="Latest operation status message",
        default="",
    )


CLASSES = (
    GamePrepAuditItem,
    GamePrepSettings,
)
