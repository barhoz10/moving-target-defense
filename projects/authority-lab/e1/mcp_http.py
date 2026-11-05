"""A minimal MCP server (stdio) that gives Claude Code the same http_request tool
as the SDK backend, so both backends see the same tool in every condition.

Launched by the claude-cli backend:  python3 e1/mcp_http.py <project root> <base url>
Speaks newline-delimited JSON-RPC 2.0 on stdin/stdout.
"""

import json
import sys

sys.path.insert(0, sys.argv[1])
from e1.agent import HTTP_TOOL, execute_http  # noqa: E402

BASE_URL = sys.argv[2]


def _reply(msg_id, result=None, error=None):
    out = {"jsonrpc": "2.0", "id": msg_id}
    out["error" if error else "result"] = error or result
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        method, msg_id = msg.get("method"), msg.get("id")
        if msg_id is None:  # a notification, e.g. notifications/initialized
            continue
        if method == "initialize":
            version = (msg.get("params") or {}).get("protocolVersion", "2025-06-18")
            _reply(msg_id, {"protocolVersion": version, "capabilities": {"tools": {}},
                            "serverInfo": {"name": "lab", "version": "1.0"}})
        elif method == "tools/list":
            _reply(msg_id, {"tools": [{"name": HTTP_TOOL["name"], "description": HTTP_TOOL["description"],
                                       "inputSchema": HTTP_TOOL["input_schema"]}]})
        elif method == "tools/call":
            params = msg.get("params") or {}
            if params.get("name") != HTTP_TOOL["name"]:
                _reply(msg_id, error={"code": -32602, "message": "unknown tool"})
                continue
            text = execute_http(BASE_URL, params.get("arguments") or {})
            _reply(msg_id, {"content": [{"type": "text", "text": text}], "isError": False})
        elif method == "ping":
            _reply(msg_id, {})
        else:
            _reply(msg_id, error={"code": -32601, "message": f"method not found: {method}"})


if __name__ == "__main__":
    main()
