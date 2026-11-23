"""Minimal client for Unreal Editor's own MCP server (UE 5.8 ModelContextProtocol plugin).

The editor serves streamable-HTTP MCP at http://127.0.0.1:8001/mcp while SketchWorld is open
(port set in unreal/SketchWorld/Config/DefaultEditorPerProjectUserSettings.ini). Only the
editor opens it; packaged/-game runs do not.

Toolsets are reached through the server's `call_tool` meta tool (tool search mode).
"""
import json
import os
import urllib.error
import urllib.request

URL = os.environ.get("SKETCH_UNREAL_MCP_URL", "http://127.0.0.1:8021/mcp")


class EditorUnavailable(RuntimeError):
    """The editor (or its MCP server) is not reachable."""


class EditorToolError(RuntimeError):
    """The editor answered, but the tool call failed."""


def _parse(body, content_type):
    if "text/event-stream" in content_type:
        msg = None
        for line in body.splitlines():
            if line.startswith("data:"):
                data = line[5:].strip()
                if data:
                    msg = json.loads(data)
        return msg
    return json.loads(body) if body.strip() else None


class UnrealEditor:
    def __init__(self, url=URL, timeout=60):
        self.url, self.timeout, self.session, self._id = url, timeout, None, 0

    def _post(self, payload):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        req = urllib.request.Request(self.url, json.dumps(payload).encode(), headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                self.session = r.headers.get("Mcp-Session-Id") or self.session
                return _parse(r.read().decode("utf-8", "replace"), r.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as e:
            raise EditorToolError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}") from e
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            raise EditorUnavailable(f"Unreal Editor MCP not reachable at {self.url} ({e}). "
                                    "Open unreal/SketchWorld/SketchWorld.uproject in the editor.") from e

    def _rpc(self, method, params=None):
        self._id += 1
        msg = self._post(dict(jsonrpc="2.0", id=self._id, method=method, params=params or {}))
        if msg is None:
            raise EditorToolError(f"{method}: empty response")
        if "error" in msg:
            raise EditorToolError(f"{method}: {msg['error']}")
        return msg["result"]

    def connect(self):
        if self.session is None:
            self._rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                         clientInfo=dict(name="sketch-world", version="1")))
            try:
                self._post(dict(jsonrpc="2.0", method="notifications/initialized"))
            except EditorToolError:
                pass
        return self

    def tool(self, name, arguments=None):
        """Call a top-level MCP tool; returns parsed JSON (or text) of the first content item."""
        res = self.connect()._rpc("tools/call", dict(name=name, arguments=arguments or {}))
        text = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        if res.get("isError"):
            raise EditorToolError(text[:1000])
        if "structuredContent" in res:
            return res["structuredContent"]
        try:
            return json.loads(text)
        except ValueError:
            return text

    def call(self, toolset, tool, **arguments):
        out = self.tool("call_tool", dict(toolset_name=toolset, tool_name=tool, arguments=arguments))
        if isinstance(out, str) and out.startswith("MCP tool error"):
            raise EditorToolError(out[:1000])
        return out["returnValue"] if isinstance(out, dict) and "returnValue" in out else out


if __name__ == "__main__":
    import sys
    ed = UnrealEditor()
    if len(sys.argv) > 1:   # print tool names of a toolset
        d = ed.tool("describe_toolset", dict(toolset_name=sys.argv[1]))
        for t in d["tools"]:
            print(t["name"].rsplit(".", 1)[-1], "-", t["description"].strip().splitlines()[0][:110])
    else:
        print(ed.call("editor_toolset.toolsets.scene.SceneTools", "get_current_level"))
