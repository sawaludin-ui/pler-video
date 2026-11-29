# Python / Blender 4.5 GUI / local MCP bridge; no scene or preferences saved.
import hashlib
import os
from pathlib import Path
import addon_utils
import bpy

os.environ["BLENDERMCP_NO_UPDATE_CHECK"] = "1"
addon_path = Path(os.environ["APPDATA"]) / "Blender Foundation/Blender/4.5/scripts/addons/blender_mcp.py"
expected = "77113ddd0bc67be75e61f2b723c5d4e2fda58e01ea207f65b03441f9d995371c"
if hashlib.sha256(addon_path.read_bytes()).hexdigest() != expected:
    raise RuntimeError("Installed addon changed since review; review before enabling")
addon_utils.enable("blender_mcp", default_set=False, persistent=False)
prefs = bpy.context.preferences.addons["blender_mcp"].preferences
prefs.bind_address = "127.0.0.1"
prefs.allow_remote_connections = False
prefs.telemetry_consent = False
bpy.context.scene.blendermcp_port = 9876
bpy.context.scene.blendermcp_auto_start_server = True
bpy.ops.blendermcp.start_server()
server = bpy.types.blendermcp_server
if not server.is_serving():
    raise RuntimeError("Local MCP bridge did not start")
print("KORI_MCP_READY", server.host, server.port, bpy.data.filepath, flush=True)
