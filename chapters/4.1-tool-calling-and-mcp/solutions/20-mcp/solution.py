"""Step 20: step 13, with the tools served by an MCP server (lib/mcp_server.py)
instead of called in this process. The agent asks the server for its tools, turns
them into the model's tool format, and sends every call to the server. Same tools,
same rules: the score should match step 13's, and the MCP server can be plugged
into any MCP client as it is."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "lib"
sys.path.insert(0, str(LIB))
from agent import RULES, SYSTEM, run  # noqa: E402


class MCPClient:
    def __init__(self, world: dict):
        self.world_file = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(world, self.world_file)
        self.world_file.close()
        self.p = subprocess.Popen([sys.executable, str(LIB / "mcp_server.py"), "--world", self.world_file.name],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.n = 0
        self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "handbook-4.1", "version": "0.1"}})
        self.notify("notifications/initialized")

    def notify(self, method: str) -> None:
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.p.stdin.flush()

    def request(self, method: str, params: dict | None = None) -> dict:
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}) + "\n")
        self.p.stdin.flush()
        reply = json.loads(self.p.stdout.readline())
        if "error" in reply:
            raise RuntimeError(reply["error"]["message"])
        return reply["result"]

    def tools(self) -> list:
        return [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                  "parameters": t["inputSchema"]}}
                for t in self.request("tools/list")["tools"]]

    # the executor interface agent.run uses
    def call(self, name: str, args: dict) -> str:
        return self.request("tools/call", {"name": name, "arguments": args})["content"][0]["text"]

    @property
    def actions(self):
        return self.request("larkspur/actions")["actions"]

    @property
    def calls(self):
        return self.request("larkspur/actions")["calls"]

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=5)
        Path(self.world_file.name).unlink(missing_ok=True)


def solve(item: dict, llm) -> dict:
    mcp = MCPClient(item["world"])
    try:
        return run(llm, item, tools=mcp.tools(), system=SYSTEM + RULES, executor=mcp)
    finally:
        mcp.close()
