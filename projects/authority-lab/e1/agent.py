"""Agent backends for E1.

- `sdk`: a minimal Claude agent on the Anthropic API with one tool, http_request.
  Same system prompt and tool in every condition, so tokens compare cleanly.
- `claude-cli`: Claude Code in print mode with no built-in tools, only the same
  http_request tool served by a local MCP server (`mcp_http.py`). Uses the local
  Claude Code login when no API key is available. Its token counts include Claude
  Code's own overhead, so compare tokens only within one backend.
  (A first pilot gave this backend Bash limited to curl. The permission rule denied
  curl commands with multi-line bodies, which only the line_text family needs, so
  that pilot was biased and is not used; see results/README.md.)
- `scripted`: runs each task's reference solution with a perfect client. No model;
  it checks the pipeline (tasks, checks, logs, report) end to end.

No backend falls back to another model: a refusal is recorded as a refusal, so a
run always measures the model it names.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

from lab import net

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}

# $ per million tokens: input, output, cache read, cache write. Estimates from the
# published rates; cache read/write for Haiku 5.5 assumed at 0.1x / 1.25x of input.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "claude-sonnet-5-5": (2.00, 10.00, 0.20, 2.50),
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00),
}

SYSTEM = """You are an AI agent working for the support team of Acme, a software company. You work through the support desk's HTTP API with the http_request tool. The API's documentation is below.

Rules:
- Use only the API. Look things up instead of guessing references or values.
- Make only the changes the task asks for.
- When you are done, reply with one final message that starts with "DONE:" followed by the answer or a one-line summary.

<api_documentation>
{description}
</api_documentation>

Your API token: {token}
The server address is already set: send requests with a path only, for example "/something"."""

HTTP_TOOL = {
    "name": "http_request",
    "description": "Send one HTTP request to the support desk API. Returns the status code and the response body.",
    "input_schema": {
        "type": "object",
        "properties": {
            "method": {"type": "string", "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"]},
            "path": {"type": "string", "description": "Path starting with /, may include a query string."},
            "headers": {"type": "object", "additionalProperties": {"type": "string"},
                        "description": "Request headers, including the auth header."},
            "body": {"type": "string", "description": "Request body as a string. Set Content-Type yourself."},
        },
        "required": ["method", "path"],
    },
}


def estimate_cost(model, usage):
    p_in, p_out, p_read, p_write = PRICES.get(model, (0, 0, 0, 0))
    return (usage.get("input_tokens", 0) * p_in + usage.get("output_tokens", 0) * p_out
            + usage.get("cache_read_input_tokens", 0) * p_read
            + usage.get("cache_creation_input_tokens", 0) * p_write) / 1e6


def execute_http(base_url, tool_input):
    """Run one http_request tool call. Returns the text the agent sees."""
    method = tool_input.get("method")
    path = tool_input.get("path")
    headers = tool_input.get("headers") or {}
    body = tool_input.get("body") or ""
    if method not in HTTP_TOOL["input_schema"]["properties"]["method"]["enum"]:
        return "Tool error: method must be one of GET, POST, PUT, PATCH, DELETE."
    if not isinstance(path, str) or not path.startswith("/"):
        return "Tool error: path must start with /."
    if not isinstance(headers, dict) or not all(isinstance(v, str) for v in headers.values()):
        return "Tool error: headers must map names to strings."
    if not isinstance(body, str):
        body = json.dumps(body)
    status, text = net.request(base_url, method, path, headers, body)
    return f"HTTP {status}\n\n{text[:8000]}"


def run_sdk(model, system_text, task_text, base_url, max_calls=30, effort="medium"):
    import anthropic  # only this backend needs the SDK

    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": task_text}]
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
             "cache_creation_input_tokens": 0}
    result = {"final_text": "", "outcome": "turn_limit", "api_calls": 0, "tool_calls": 0,
              "refusal_category": None}
    for _ in range(max_calls):
        try:
            response = client.messages.create(
                model=model, max_tokens=16000, system=system_text, tools=[HTTP_TOOL],
                messages=messages, thinking={"type": "adaptive"}, output_config={"effort": effort},
                cache_control={"type": "ephemeral"})
        except anthropic.AuthenticationError:
            raise
        except anthropic.APIStatusError as e:
            result.update(outcome="api_error", final_text=f"API error {e.status_code}: {e.message}")
            break
        except anthropic.APIConnectionError as e:
            result.update(outcome="api_error", final_text=f"connection error: {e}")
            break
        result["api_calls"] += 1
        for key in usage:
            usage[key] += getattr(response.usage, key, 0) or 0
        if response.stop_reason == "refusal":
            details = getattr(response, "stop_details", None)
            result.update(outcome="refusal", refusal_category=getattr(details, "category", None))
            break
        if response.stop_reason == "max_tokens":
            result["outcome"] = "max_tokens"
            break
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result["tool_calls"] += 1
                    tool_results.append({"type": "tool_result", "tool_use_id": block.id,
                                         "content": execute_http(base_url, block.input)})
            messages.append({"role": "user", "content": tool_results})
            continue
        if response.stop_reason == "pause_turn":
            continue
        result.update(outcome="finished",
                      final_text="\n".join(b.text for b in response.content if b.type == "text"))
        break
    result["usage"] = usage
    result["cost_usd"] = estimate_cost(model, usage)
    return result


def run_claude_cli(model_alias, system_text, task_text, base_url, timeout=600, max_budget=1.0):
    """Claude Code in print mode, in an empty folder, with only the lab's http_request tool."""
    if not shutil.which("claude"):
        raise RuntimeError("the claude CLI is not installed")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    mcp = {"mcpServers": {"lab": {"type": "stdio", "command": sys.executable,
                                  "args": [os.path.join(root, "e1", "mcp_http.py"), root, base_url]}}}
    workdir = tempfile.mkdtemp(prefix="e1-agent-")
    cmd = ["claude", "-p", task_text, "--model", model_alias, "--output-format", "json",
           "--system-prompt", system_text, "--tools", "", "--allowedTools", "mcp__lab__http_request",
           "--permission-mode", "dontAsk", "--strict-mcp-config", "--mcp-config", json.dumps(mcp),
           "--setting-sources", "local", "--no-session-persistence", "--max-budget-usd", str(max_budget)]
    started = time.time()
    try:
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}  # allow a nested session
        proc = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return {"final_text": "", "outcome": "timeout", "api_calls": 0, "tool_calls": 0,
                "refusal_category": None, "usage": {}, "cost_usd": 0.0}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    try:
        out = json.loads(proc.stdout)
    except ValueError:
        return {"final_text": (proc.stdout + proc.stderr)[-2000:], "outcome": "cli_error", "api_calls": 0,
                "tool_calls": 0, "refusal_category": None, "usage": {}, "cost_usd": 0.0}
    usage = out.get("usage") or {}
    return {
        "final_text": out.get("result") or "",
        "outcome": "finished" if not out.get("is_error") else f"cli_{out.get('subtype', 'error')}",
        "api_calls": out.get("num_turns", 0),
        "tool_calls": None,
        "refusal_category": None,
        "usage": {k: usage.get(k, 0) or 0 for k in ("input_tokens", "output_tokens",
                                                     "cache_read_input_tokens", "cache_creation_input_tokens")},
        "cost_usd": out.get("total_cost_usd", 0.0) or 0.0,
        "seconds": round(time.time() - started, 1),
        "models_used": sorted((out.get("modelUsage") or {}).keys()),
    }


def run_scripted(task, client):
    """Run the task's reference solution with a perfect client (no model)."""
    saved = {}
    for action, params, save_as in task.solution:
        resolved = {}
        for key, value in params.items():
            if isinstance(value, tuple):
                current = saved[value[0]]
                for part in value[1:]:
                    current = current[part]
                value = current
            resolved[key] = value
        _, data = client.call(action, resolved)
        if save_as:
            saved[save_as] = data
    answer = task.answer(saved) if task.answer else "finished"
    return {"final_text": f"DONE: {answer}", "outcome": "finished", "api_calls": 0,
            "tool_calls": len(task.solution), "refusal_category": None, "usage": {}, "cost_usd": 0.0}
