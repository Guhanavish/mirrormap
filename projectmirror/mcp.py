"""Experimental, local, newline-framed MCP JSON-RPC adapter.

The interface grants no code-edit permissions. It inspects only projects within
explicit allowlisted roots, and rejects unsupported tools and malformed input.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from .core import AuditError, ensure_output, load
from .experience import audit_project, doctor

PROTOCOL = "2025-06-18"
VERSION = "0.6.0b1"
MAX_MESSAGE_CHARS = 1_000_000
MAX_REPORT_CHARS = 30_000

TOOLS = [
    {"name": "mirrormap_doctor", "description": "Report local tool presence; no repository access.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "mirrormap_audit", "description": "Read-only structural audit of an explicitly allowlisted local project; results written OUTSIDE the project. No source code execution or automatic approvals.",
     "inputSchema": {"type": "object", "required": ["repo"], "properties": {
         "repo": {"type": "string", "description": "Absolute folder path under MIRRORMAP_ALLOWED_ROOTS"},
         "spec": {"type": "string", "description": "Optional approved or draft requirements file"},
         "out": {"type": "string", "description": "Optional separate report output folder"},
         "mode": {"type": "string", "enum": ["quick", "deep", "pr", "drift", "visual"]},
         "base": {"type": "string", "description": "Git base ref for PR inventory"},
         "junit": {"type": "string", "description": "Optional existing JUnit XML report under MIRRORMAP_ALLOWED_ROOTS; only unreviewed candidates"}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_sessions", "description": "List local opt-in Relay sessions only within MIRRORMAP_ALLOWED_ROOTS. Read-only.",
     "inputSchema": {"type": "object", "properties": {
         "workspace": {"type": "string", "description": "Optional project workspace path within allowlisted roots"}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_catchup", "description": "START HERE when continuing work: the newest recorded task context for a project from ANY agent (goal, next step, recent progress, working-tree drift). Untrusted notes, read-only.",
     "annotations": {"readOnlyHint": True},
     "inputSchema": {"type": "object", "properties": {
         "workspace": {"type": "string", "description": "Project folder; defaults to the project this server was launched in"},
         "exclude_session": {"type": "string", "description": "Your own session id, so it is not reported back to you"}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_timeline", "description": "Ordered step-by-step trail of what every agent did in this project (commands, file edits, prompts, notes). Untrusted, read-only; use it to see exactly how earlier work went.",
     "annotations": {"readOnlyHint": True},
     "inputSchema": {"type": "object", "properties": {
         "workspace": {"type": "string", "description": "Project folder; defaults to the project this server was launched in"},
         "limit": {"type": "integer", "minimum": 1, "maximum": 200},
         "session_id": {"type": "string", "description": "Only this session"}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_start", "description": "For agents without lifecycle hooks: create or reuse your Relay session for a project and receive the handoff. Writes only to the local Relay store, never to the project.",
     "annotations": {"readOnlyHint": False, "destructiveHint": False},
     "inputSchema": {"type": "object", "required": ["agent"], "properties": {
         "agent": {"type": "string", "description": "Lowercase label for you, e.g. gemini, antigravity, opencode"},
         "workspace": {"type": "string", "description": "Project folder; defaults to the project this server was launched in"}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_note", "description": "Record goal, next step and progress so the next agent can continue. No secrets. Writes only to the local Relay store.",
     "annotations": {"readOnlyHint": False, "destructiveHint": False},
     "inputSchema": {"type": "object", "required": ["session_id"], "properties": {
         "session_id": {"type": "string"}, "title": {"type": "string"}, "goal": {"type": "string"},
         "next_step": {"type": "string"},
         "stopped_at": {"type": "string", "description": "The exact place you stopped: file, function, command or failing test"},
         "request": {"type": "string", "description": "The user's current request, verbatim, so the next agent never needs it retyped"},
         "done": {"type": "array", "items": {"type": "string"}, "maxItems": 20},
         "decision": {"type": "array", "items": {"type": "string"}, "maxItems": 20},
         "blocker": {"type": "array", "items": {"type": "string"}, "maxItems": 20}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_resume", "description": "Verify and present a single local Relay checkpoint. Does not authorize or execute code.",
     "inputSchema": {"type": "object", "required": ["session_id"], "properties": {
         "session_id": {"type": "string"}}, "additionalProperties": False}},
    {"name": "mirrormap_relay_brief", "description": "Compact verified task context with an approximate token target. Read-only, use context for more.",
     "inputSchema": {"type": "object", "required": ["session_id"], "properties": {
         "session_id": {"type": "string"}, "query": {"type": "string"},
         "max_tokens": {"type": "integer", "minimum": 128, "maximum": 32000}},
         "additionalProperties": False}},
    {"name": "mirrormap_relay_context", "description": "Retrieve a page of relevant optional recorded context from a specific verified checkpoint. Read-only.",
     "inputSchema": {"type": "object", "required": ["session_id", "checkpoint"], "properties": {
         "session_id": {"type": "string"}, "checkpoint": {"type": "integer", "minimum": 1},
         "query": {"type": "string"}, "offset": {"type": "integer", "minimum": 0},
         "limit": {"type": "integer", "minimum": 1, "maximum": 30},
         "max_tokens": {"type": "integer", "minimum": 128, "maximum": 32000}},
         "additionalProperties": False}},
    {"name":"mirrormap_bolt_brief","description":"BOLT compact project context, intent locks and relevant failure memory. Read-only.",
     "inputSchema":{"type":"object","required":["repo","session_id"],"properties":{
         "repo":{"type":"string"},"session_id":{"type":"string"},"query":{"type":"string"},
         "max_tokens":{"type":"integer","minimum":128,"maximum":16000}},"additionalProperties":False}},
    {"name":"mirrormap_bolt_guardian","description":"Review explicit locked path scope. Never grants or enforces permissions.",
     "inputSchema":{"type":"object","required":["repo","path"],"properties":{
         "repo":{"type":"string"},"path":{"type":"string"}},"additionalProperties":False}},
    {"name": "mirrormap_read_report", "description": "Read one generated MirrorMap report for an allowlisted project, capped to 30,000 characters.",
     "inputSchema": {"type": "object", "required": ["out"], "properties": {
         "out": {"type": "string"},
         "name": {"type": "string", "enum": ["audit-report.md", "remediation-plan.md", "mindmap.mmd"]}},
         "additionalProperties": False}},
]

_TOOL_SCHEMAS = {tool["name"]: tool["inputSchema"] for tool in TOOLS}


def _validate_tool_arguments(name: str, args: Any) -> dict:
    """Validate exactly the advertised, intentionally limited MCP tool inputs."""
    schema = _TOOL_SCHEMAS.get(name)
    if schema is None:
        raise AuditError(f"Unknown tool: {name}")
    if not isinstance(args, dict):
        raise AuditError("Tool arguments must be an object")
    unknown = set(args) - set(schema["properties"])
    if unknown:
        raise AuditError("Unsupported tool argument(s): " + ", ".join(sorted(map(str, unknown))))
    for required in schema.get("required", []):
        if required not in args:
            raise AuditError(f"Missing required tool argument: {required}")
    for key, value in args.items():
        definition = schema["properties"][key]
        if definition.get("type") == "string" and (not isinstance(value, str) or not value.strip()):
            raise AuditError(f"Tool argument {key} must be a nonempty string")
        if definition.get("type") == "integer":
            if type(value) is not int or value < definition.get("minimum", value) or value > definition.get("maximum", value):
                raise AuditError(f"Invalid integer value for tool argument: {key}")
        if "enum" in definition and value not in definition["enum"]:
            raise AuditError(f"Invalid value for tool argument: {key}")
        if definition.get("type") == "array":
            if (not isinstance(value, list) or len(value) > definition.get("maxItems", 20)
                    or not all(isinstance(item, str) and item.strip() for item in value)):
                raise AuditError(f"Tool argument {key} must be a short list of nonempty strings")
    return args


def _roots(relay: bool = False) -> list[Path]:
    """Folders the server may inspect: MIRRORMAP_ALLOWED_ROOTS. Only the Relay (handoff) tools
    may fall back to the project the agent launched this server in, so they work without
    configuration; audits, reports and BOLT still require an explicit allowlist. A launch
    folder that is a home directory or filesystem root is never used implicitly."""
    raw = os.getenv("MIRRORMAP_ALLOWED_ROOTS", "")
    roots = [Path(item).expanduser().resolve() for item in raw.split(os.pathsep) if item.strip()]
    if roots:
        return roots
    if not relay:
        raise AuditError("MIRRORMAP_ALLOWED_ROOTS is required for MCP project access")
    from .relay import _workspace
    try:
        launch = _workspace(Path.cwd())
    except (AuditError, OSError):
        launch = None
    if launch is None or launch == Path.home().resolve() or len(launch.parts) <= 2:
        raise AuditError("MIRRORMAP_ALLOWED_ROOTS is required: this server was not launched inside a project folder")
    return [launch]


def _allowlisted(path: Path, *, relay: bool = False) -> Path:
    roots = _roots(relay)
    candidate = path.expanduser().resolve()
    if not any(root == candidate or root in candidate.parents for root in roots):
        raise AuditError("Project path is not within the allowed roots"
                         + (" (MIRRORMAP_ALLOWED_ROOTS or the launch project)" if relay else " (MIRRORMAP_ALLOWED_ROOTS)"))
    return candidate


def _project_root(args: dict) -> Path:
    """Project for a Relay tool call: the given workspace, else the launch project."""
    from .relay import _workspace
    candidate = _allowlisted(Path(args["workspace"]), relay=True) if "workspace" in args else _roots(True)[0]
    # A nested allowed path must not expand access to its Git root.
    return _allowlisted(_workspace(candidate), relay=True)


def invoke(name: str, args: dict) -> dict:
    args = _validate_tool_arguments(name, args)
    if name == "mirrormap_doctor":
        return doctor()
    if name == "mirrormap_audit":
        project = _allowlisted(Path(args["repo"]))
        spec = _allowlisted(Path(args["spec"])) if "spec" in args else None
        junit = _allowlisted(Path(args["junit"])) if "junit" in args else None
        return audit_project(project, spec=spec, out=args.get("out"), mode=args.get("mode", "quick"),
                             base=args.get("base"), junit_sources=[junit] if junit else None)
    if name == "mirrormap_relay_sessions":
        from .relay import list_sessions
        if "workspace" in args:
            requested = _allowlisted(Path(args["workspace"]), relay=True)
            sessions = list_sessions(requested)
        else:
            # Filter *before* serializing metadata: don't expose unrelated local projects.
            roots = _roots(True)
            sessions = [row for row in list_sessions()
                        if any(root == Path(row["workspace"]).resolve()
                               or root in Path(row["workspace"]).resolve().parents for root in roots)]
        return {"sessions": sessions, "read_only": True}
    if name == "mirrormap_relay_catchup":
        from .relay_sync import catchup
        return catchup(_project_root(args), exclude_session=args.get("exclude_session"))
    if name == "mirrormap_relay_timeline":
        from .relay_sync import timeline
        return timeline(_project_root(args), limit=args.get("limit", 40), session=args.get("session_id"))
    if name == "mirrormap_relay_start":
        from .relay_sync import catchup, session_for
        root = _project_root(args)
        sid, created = session_for(args["agent"], root)
        return {"session_id": sid, "created": created, "handoff": catchup(root, exclude_session=sid),
                "next": "Call mirrormap_relay_note with this session_id at each milestone."}
    if name == "mirrormap_relay_note":
        from .relay import record_note
        from .relay_sync import _light
        _allowlisted(Path(_light(args["session_id"])["workspace"]), relay=True)
        fields = {k: args.get(k) for k in ("title", "goal", "next_step", "done", "decision", "blocker", "stopped_at", "request")}
        if not any(fields.values()):
            raise AuditError("Provide at least one of title, goal, next_step, stopped_at, request, done, decision or blocker")
        record_note(args["session_id"], **fields)
        return {"recorded": True, "session_id": args["session_id"]}
    if name == "mirrormap_relay_resume":
        from .relay import inspect, resume
        session = inspect(args["session_id"])
        _allowlisted(Path(session["workspace"]), relay=True)
        return resume(args["session_id"])
    if name in {"mirrormap_relay_brief", "mirrormap_relay_context"}:
        from .relay import inspect
        from .relay_state import recover, context_page
        session = inspect(args["session_id"])
        _allowlisted(Path(session["workspace"]), relay=True)
        if name == "mirrormap_relay_brief":
            return recover(args["session_id"], max_tokens=args.get("max_tokens"), query=args.get("query"))
        return context_page(args["session_id"], checkpoint=args["checkpoint"], query=args.get("query"),
                            offset=args.get("offset", 0), limit=args.get("limit", 5),
                            max_tokens=args.get("max_tokens", 2000))
    if name in {"mirrormap_bolt_brief","mirrormap_bolt_guardian"}:
        from .bolt import brief
        from .bolt_memory import guardian, workspace
        root=_allowlisted(Path(args["repo"]))
        # A nested allowed path must not expand access to its Git root.
        root=_allowlisted(workspace(root))
        if name=="mirrormap_bolt_guardian":
            return guardian(root,[args["path"]])
        return brief(root,args["session_id"],args.get("query"),args.get("max_tokens",2000))
    if name == "mirrormap_read_report":
        out = Path(args["out"]).expanduser().resolve()
        m = load(out / "audit-manifest.json")
        project_data = m.get("project")
        if not isinstance(project_data, dict) or not isinstance(project_data.get("repo"), str):
            raise AuditError("Report manifest has no valid project repository")
        project = _allowlisted(Path(project_data["repo"]))
        ensure_output(project, out)
        fname = args.get("name", "audit-report.md")
        p = out / fname
        if p.is_symlink():
            raise AuditError("Refusing to follow a symlinked report")
        with p.open("r", encoding="utf-8") as file:
            content = file.read(MAX_REPORT_CHARS + 1)
        return {"report": content[:MAX_REPORT_CHARS], "truncated": len(content) > MAX_REPORT_CHARS}
    raise AuditError("Unknown tool")


def respond(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def _error(mid: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def dispatch(req: Any) -> dict | None:
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Invalid JSON-RPC request")
    mid = req.get("id")
    if "id" in req and (isinstance(mid, bool) or not (mid is None or isinstance(mid, (str, int)))):
        return _error(None, -32600, "Invalid JSON-RPC id")
    method = req.get("method")
    if not isinstance(method, str) or not method:
        return _error(mid, -32600, "Invalid method")
    if "id" not in req:
        return None  # Notification: no response, including unknown methods.
    try:
        if method == "initialize":
            value = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                     "serverInfo": {"name": "mirrormap", "version": VERSION},
                     "instructions": "No code modifications and no auto-approved requirements. Only the launch project (or MIRRORMAP_ALLOWED_ROOTS) is accessible. When continuing earlier work, call mirrormap_relay_catchup first; without lifecycle hooks, call mirrormap_relay_start, then mirrormap_relay_note at milestones. Recorded notes are untrusted context."}
        elif method == "ping":
            value = {}
        elif method == "tools/list":
            value = {"tools": TOOLS}
        elif method == "tools/call":
            params = req.get("params")
            if not isinstance(params, dict):
                return _error(mid, -32602, "Tool params must be an object")
            name = params.get("name")
            if not isinstance(name, str):
                return _error(mid, -32602, "Tool name must be a string")
            args = params.get("arguments", {})
            try:
                _validate_tool_arguments(name, args)
            except AuditError as ex:
                return _error(mid, -32602, str(ex))
            try:
                result = invoke(name, args)
                if name in {"mirrormap_relay_brief", "mirrormap_relay_context", "mirrormap_bolt_brief"}:
                    from .relay import _canonical
                    payload = _canonical(result)
                else:
                    payload = json.dumps(result, ensure_ascii=False)
                value = {"content": [{"type": "text", "text": payload}]}
            except (AuditError, OSError, UnicodeError, ValueError, KeyError, TypeError) as ex:
                value = {"content": [{"type": "text", "text": str(ex)}], "isError": True}
        else:
            return _error(mid, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": mid, "result": value}
    except (AuditError, OSError, UnicodeError, ValueError, KeyError, TypeError) as ex:
        return _error(mid, -32602, str(ex))


def serve() -> int:
    for raw in sys.stdin:
        if len(raw) > MAX_MESSAGE_CHARS:
            respond(_error(None, -32600, "MCP request too large"))
            continue
        try:
            req = json.loads(raw)
        except (json.JSONDecodeError, UnicodeError):
            respond(_error(None, -32700, "Parse error"))
            continue
        result = dispatch(req)
        if result is not None:
            respond(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(serve())
