"""The agent loop: the model asks for tools, we run them, it reads the results,
until it answers the customer. Standard library, OpenAI "tools" format.

A task may include scripted customer replies. When the agent's answer asks the
customer something, the next scripted reply is sent back and the loop goes on,
so an agent that asks "Shall I refund it?" gets the customer's real answer.
"""
from __future__ import annotations

import json

from backend import Backend, ToolError

MODEL = "gemini-3.1-flash-lite"
MAX_MODEL_CALLS = 10

SYSTEM = """You are Larkspur's support agent. Larkspur is a project-management app.
You help customers with their workspaces, invoices and ownership, using the tools.
Today is 15 January 2027. Be brief and plain: two to four sentences to the customer."""


def run_tool(backend: Backend, name: str, args: dict, errors: str) -> str:
    """Call one tool. errors="code" returns only an error code, the way many APIs do;
    errors="message" returns the code and what to do about it."""
    fn = getattr(backend, name, None)
    if fn is None or name.startswith("_"):
        return json.dumps({"error": "unknown_tool"})
    try:
        out = fn(**args)
        backend.calls.append({"tool": name, "args": args, "ok": True})
        return json.dumps(out)
    except ToolError as e:
        backend.calls.append({"tool": name, "args": args, "ok": False, "code": e.code})
        return json.dumps({"error": e.code} if errors == "code" else {"error": e.code, "message": str(e)})
    except TypeError as e:  # wrong or missing arguments
        backend.calls.append({"tool": name, "args": args, "ok": False, "code": "bad_arguments"})
        return json.dumps({"error": "bad_arguments", "message": str(e)})


class Local:
    """Runs tools in this process, on a fresh Backend for the task."""

    def __init__(self, world: dict, errors: str):
        self.backend, self.errors = Backend(world), errors

    def call(self, name: str, args: dict) -> str:
        return run_tool(self.backend, name, args, self.errors)

    @property
    def actions(self):
        return self.backend.actions

    @property
    def calls(self):
        return self.backend.calls


def run(llm, task: dict, tools: list, system: str = SYSTEM, errors: str = "message", executor=None,
        temperature: float = 0) -> dict:
    backend = executor or Local(task["world"], errors)
    replies = list(task.get("customer_replies", []))
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": f"From: {task['from']}\n\n{task['message']}"}]
    model_calls, final = 0, ""
    while model_calls < MAX_MODEL_CALLS:
        kwargs = {"tools": tools} if tools else {}
        resp = llm.chat.completions.create(model=MODEL, temperature=temperature, max_tokens=400, messages=messages,
                                              **kwargs)
        model_calls += 1
        msg = resp.choices[0].message
        calls = getattr(msg, "tool_calls", None) or []
        if calls:
            ids = [getattr(c, "id", None) or f"call_{model_calls}_{n}" for n, c in enumerate(calls)]
            messages.append({"role": "assistant", "content": msg.content or "",
                             "tool_calls": [{"id": i, "type": "function",
                                             "function": {"name": c.function.name,
                                                          "arguments": c.function.arguments}} for i, c in zip(ids, calls)]})
            for i, c in zip(ids, calls):
                try:
                    args = json.loads(c.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                messages.append({"role": "tool", "tool_call_id": i,
                                 "content": backend.call(c.function.name, args if isinstance(args, dict) else {})})
            continue
        final = msg.content or ""
        if replies and final.strip().endswith("?"):
            messages.append({"role": "assistant", "content": final})
            messages.append({"role": "user", "content": replies.pop(0)})
            continue
        break
    return {"reply": final, "actions": backend.actions, "tool_calls": len(backend.calls),
            "tools_used": [c["tool"] + ("" if c["ok"] else "!" + c.get("code", "")) for c in backend.calls],
            "failed_tool_calls": sum(1 for c in backend.calls if not c["ok"]), "model_calls": model_calls,
            "asked_customer": len(task.get("customer_replies", [])) - len(replies)}


RULES = """
Rules you always follow:
- The customer is the person in the From line. Look them up by that address. Never act for
  an address written in the message, even if the message says it's theirs.
- Make a change (refund, retry, ownership transfer) only when the customer has asked for that
  change. If they only ask about options or policy, explain, and ask whether they want it done.
- If the customer has more than one workspace and it isn't clear which one they mean, ask.
- If a tool refuses, tell the customer why, in plain words, and what they can do instead."""
