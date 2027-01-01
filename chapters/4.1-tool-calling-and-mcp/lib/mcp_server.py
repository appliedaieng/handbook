"""A small MCP server for the Larkspur tools: JSON-RPC 2.0 over stdin and stdout,
standard library only.

MCP (Model Context Protocol) is a standard way for an app to offer tools to any
model client: the client asks the server which tools it has (tools/list) and calls
them (tools/call). The tool definitions here are the ones from lib/tools.py, so a
tool written once works in our agent loop and in any MCP client.

    python lib/mcp_server.py --world task_world.json

The world file is one task's account data. `larkspur/actions` is not part of MCP:
the Handbook's test harness uses it to read what changed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent import run_tool  # noqa: E402
from backend import Backend  # noqa: E402
from tools import GOOD  # noqa: E402

PROTOCOL = "2025-06-18"
TOOLS = [{"name": t["function"]["name"], "description": t["function"]["description"],
          "inputSchema": t["function"]["parameters"]} for t in GOOD]


def handle(backend: Backend, req: dict) -> dict | None:
    method, rid, params = req.get("method"), req.get("id"), req.get("params") or {}
    if rid is None:  # a notification, such as notifications/initialized: no reply
        return None
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "larkspur-support", "version": "0.1"}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        text = run_tool(backend, params.get("name", ""), params.get("arguments") or {}, "message")
        result = {"content": [{"type": "text", "text": text}], "isError": '"error"' in text[:12]}
    elif method == "larkspur/actions":
        result = {"actions": backend.actions, "calls": backend.calls}
    else:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"unknown method {method}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    backend = Backend(json.loads(Path(ap.parse_args().world).read_text()))
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            out = handle(backend, req)
        if out is not None:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
