"""GamePrep Lite Blender 5.2+ extension package."""

from __future__ import annotations

import bpy

from . import audit, ops, ui

CLASSES = (
    *audit.CLASSES,
    *ops.CLASSES,
    *ui.CLASSES,
)


def register() -> None:
    """Register property groups, operators, UI panel, and scene properties."""
    registered: list[type] = []
    try:
        for cls in CLASSES:
            bpy.utils.register_class(cls)
            registered.append(cls)
        bpy.types.Scene.gameprep_settings = bpy.props.PointerProperty(
            type=audit.GamePrepSettings
        )
        bpy.types.Scene.gameprep_audit_results = bpy.props.CollectionProperty(
            type=audit.GamePrepAuditItem
        )
    except Exception:
        if hasattr(bpy.types.Scene, "gameprep_audit_results"):
            del bpy.types.Scene.gameprep_audit_results
        if hasattr(bpy.types.Scene, "gameprep_settings"):
            del bpy.types.Scene.gameprep_settings
        for cls in reversed(registered):
            bpy.utils.unregister_class(cls)
        raise


def unregister() -> None:
    """Unregister scene properties and classes in reverse order."""
    if hasattr(bpy.types.Scene, "gameprep_audit_results"):
        del bpy.types.Scene.gameprep_audit_results
    if hasattr(bpy.types.Scene, "gameprep_settings"):
        del bpy.types.Scene.gameprep_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
