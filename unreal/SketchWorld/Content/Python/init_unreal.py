"""Runs at editor start (PythonScriptPlugin). Registers the Sketch World editor MCP toolset (R-15).

Commandlets (-run=pythonscript, automation) may have no toolset registry; registration is then skipped.
"""
import unreal

try:
    from toolset_registry.registration import Registration
    from sketch_world_toolset.tools import SketchWorldTools

    _registration = Registration([SketchWorldTools])
    if _registration.register():
        unreal.log("SketchWorld: registered editor MCP toolset SketchWorldTools")
    else:
        unreal.log("SketchWorld: toolset registry unavailable; SketchWorldTools not registered")
except Exception as e:  # never break editor start or commandlets
    unreal.log_warning(f"SketchWorld: SketchWorldTools registration failed: {e}")
