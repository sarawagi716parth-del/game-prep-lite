"""3D Viewport N-panel UI for GamePrep Lite."""

from __future__ import annotations

import textwrap

import bpy


def _draw_wrapped(
    layout: bpy.types.UILayout,
    text: str,
    *,
    width: int = 30,
    icon: str = "NONE",
    indent: bool = False,
) -> None:
    lines = textwrap.wrap(text, width=width, break_long_words=True, break_on_hyphens=True) or [text]
    col = layout.column(align=True)
    for idx, line in enumerate(lines):
        row = col.row(align=True)
        if indent:
            spacer = row.row(align=True)
            spacer.scale_x = 0.35
            spacer.label(text="")
        row.label(text=line, icon=icon if idx == 0 else "NONE")


class GAMEPREP_PT_main_panel(bpy.types.Panel):
    """Main sidebar panel under the GamePrep tab."""

    bl_label = "GamePrep Lite"
    bl_idname = "GAMEPREP_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "GamePrep"

    def draw(self, context: bpy.types.Context) -> None:
        layout = self.layout
        scene = context.scene
        settings = scene.gameprep_settings

        col = layout.column(align=True)
        col.operator("gameprep.audit_selected", icon="CHECKMARK")
        col.operator("gameprep.fix_transforms_pivot", icon="OBJECT_ORIGIN")

        rename_box = layout.box()
        rename_box.prop(settings, "rename_prefix")
        op_rename = rename_box.operator("gameprep.batch_rename_agent_safe", icon="SORTALPHA")
        op_rename.prefix = settings.rename_prefix

        export_box = layout.box()
        export_box.prop(settings, "export_preset")
        export_box.prop(settings, "output_dir")
        op_export = export_box.operator("gameprep.export_preset", icon="EXPORT")
        op_export.preset = settings.export_preset
        op_export.output_dir = settings.output_dir

        if settings.last_status:
            status_box = layout.box()
            _draw_wrapped(status_box, settings.last_status, width=32, icon="INFO")

        results = scene.gameprep_audit_results
        if len(results) > 0:
            report_box = layout.box()
            report_box.label(text=f"Audit Report ({len(results)})", icon="INFO")
            for item in results:
                entry = report_box.box()
                entry_col = entry.column(align=True)
                icon = "CHECKMARK" if item.passed else "ERROR"
                _draw_wrapped(
                    entry_col,
                    f"{item.object_name} ({item.triangle_count}t)",
                    width=30,
                    icon=icon,
                )
                if item.passed:
                    _draw_wrapped(entry_col, "OK - Game Ready", width=28, indent=True)
                else:
                    _draw_wrapped(entry_col, f"Issues: {item.summary}", width=28, indent=True)


CLASSES = (
    GAMEPREP_PT_main_panel,
)
