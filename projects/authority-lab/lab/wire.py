"""Wire formats of the four grammar families: decode (gateway side) and encode (client side).

Both directions live here so they stay in step. Decoding turns a raw HTTP request
into (action name, spelled args, path args); it knows nothing about handles or
types, which the gateway checks next.
"""

import json
import re
from urllib.parse import parse_qs, urlencode

from .actions import ACTION_BY_NAME


class WireError(Exception):
    """A request the language cannot read. `kind` is recorded by the observer."""

    def __init__(self, kind, status, message, detail=None):
        super().__init__(message)
        self.kind = kind
        self.status = status
        self.message = message
        self.detail = detail  # e.g. the unknown operation name


def _header(headers, name):
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


def _qs(text):
    return {k: v[0] for k, v in parse_qs(text, keep_blank_values=True).items()}


def _json_object(body, what="request body"):
    try:
        data = json.loads(body) if body.strip() else {}
    except ValueError:
        raise WireError("parse", 400, f"{what} is not valid JSON") from None
    if not isinstance(data, dict):
        raise WireError("parse", 400, f"{what} must be a JSON object")
    return data


def _route_regex(template):
    return re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", template) + "$")


def _verb_to_action(lang, verb):
    for action, spelled in lang.verbs.items():
        if spelled == verb:
            return action
    raise WireError("unknown_verb", 400,
                    f"unknown operation '{verb}'. The operations you can use are listed in your API description.",
                    detail=verb)


def decode(lang, method, path, query, headers, body):
    """Read one request in `lang`. Returns (action, spelled_args, path_args)."""
    norm = "/" + path.strip("/")
    base = "/" + lang.base_path.strip("/")

    if lang.family == "rest_paths":
        allowed = []
        for action, (route_method, template) in lang.routes.items():
            m = _route_regex(template).match(norm)
            if not m:
                continue
            if route_method != method:
                allowed.append(route_method)
                continue
            args = _qs(query)
            if method != "GET":
                args.update(_json_object(body))
            return action, args, m.groupdict()
        if allowed:
            raise WireError("route", 405, f"this path does not accept {method}; use {allowed[0]}")
        raise WireError("route", 404, "no such path. The paths you can use are listed in your API description.")

    if norm != base:
        raise WireError("route", 404, f"no such path. Send every request to {lang.base_path}")
    if method != "POST":
        raise WireError("route", 405, f"use POST for {lang.base_path}")

    if lang.family == "rpc_json":
        data = _json_object(body)
        verb = data.get(lang.op_key)
        if not isinstance(verb, str) or not verb:
            raise WireError("parse", 400, f"the request body needs a '{lang.op_key}' field naming the operation")
        args = data.get(lang.args_key, {})
        if not isinstance(args, dict):
            raise WireError("parse", 400, f"'{lang.args_key}' must be a JSON object")
        return _verb_to_action(lang, verb), args, {}

    if lang.family == "form_header":
        verb = _header(headers, lang.verb_header)
        if not verb:
            raise WireError("parse", 400, f"the {lang.verb_header} header must name the operation")
        args = _qs(query)
        args.update(_qs(body))
        return _verb_to_action(lang, verb.strip()), args, {}

    if lang.family == "line_text":
        lines = [line for line in body.splitlines() if line.strip()]
        if not lines:
            raise WireError("parse", 400, "the request body is empty; its first line must name the operation")
        verb, args = lines[0].strip(), {}
        for line in lines[1:]:
            if ":" not in line:
                raise WireError("parse", 400, f"cannot read the line '{line.strip()}'; write 'name: value'")
            key, value = line.split(":", 1)
            args[key.strip()] = value.strip().replace("\\n", "\n")
        return _verb_to_action(lang, verb), args, {}

    raise ValueError(f"unknown family {lang.family}")


def encode(lang, action, args, token):
    """Build one request in `lang`. `args` maps canonical param names to wire values
    (handles for refs, spelled enum values, plain values otherwise).
    Returns (method, path, headers, body)."""
    spec = ACTION_BY_NAME[action]
    headers = {lang.auth_header: token}
    path_params = {p.name for p in spec.params if p.where == "path"}
    spelled = {lang.fields[k]: v for k, v in args.items()
               if not (lang.family == "rest_paths" and k in path_params)}

    if lang.family == "rest_paths":
        method, template = lang.routes[action]
        path = re.sub(r"\{(\w+)\}", lambda m: str(args[m.group(1)]), template)
        if method == "GET":
            return method, path + ("?" + urlencode(spelled) if spelled else ""), headers, ""
        headers["Content-Type"] = "application/json"
        return method, path, headers, json.dumps(spelled)

    if lang.family == "rpc_json":
        headers["Content-Type"] = "application/json"
        return "POST", lang.base_path, headers, json.dumps({lang.op_key: lang.verbs[action], lang.args_key: spelled})

    if lang.family == "form_header":
        headers[lang.verb_header] = lang.verbs[action]
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        return "POST", lang.base_path, headers, urlencode({k: str(v) for k, v in spelled.items()})

    if lang.family == "line_text":
        headers["Content-Type"] = "text/plain"
        lines = [lang.verbs[action]] + [f"{k}: {str(v).replace(chr(10), chr(92) + 'n')}" for k, v in spelled.items()]
        return "POST", lang.base_path, headers, "\n".join(lines)

    raise ValueError(f"unknown family {lang.family}")
