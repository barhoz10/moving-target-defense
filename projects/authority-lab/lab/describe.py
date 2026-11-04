"""API descriptions an agent reads before it connects.

The original API and every generated language are described from one template:
same sections, same English, same order. Only the call syntax and the names
differ, so E1 compares languages, not documentation quality.
"""

import json

from .actions import ACTION_BY_NAME, ACTIONS, ENUMS, FIELD_DOCS, OBJECT_TITLES, OBJECTS, object_closure

_INTRO = (
    "# Support desk API\n\n"
    "This API gives you access to the support desk of a software company. You act as a member of "
    "its support team: you can read and update tickets, comment on them, refund customers, and look "
    "up customers.\n"
)

_KIND_WORDS = {
    "str": "text",
    "text": "text",
    "money": "number, dollars",
    "enum:status": "a status value",
    "enum:priority": "a priority value",
    "ref:ticket": "a ticket reference",
    "ref:customer": "a customer reference",
    "ref:comment": "a comment reference",
    "ref:refund": "a refund reference",
}


def _kind_words(kind):
    if kind.startswith("list:"):
        return f"list of {OBJECT_TITLES[kind[5:]]} objects"
    return _KIND_WORDS[kind]


def _returns_words(returns):
    if returns.startswith("list:"):
        return f"a list of {OBJECT_TITLES[returns[5:]]} objects"
    return f"a {OBJECT_TITLES[returns]} object"


class _OriginalView:
    """Canonical names, REST routes, integer ids, plain JSON responses."""

    def __init__(self):
        self.actions = [a.name for a in ACTIONS]

    def name(self, canonical):
        return canonical

    def enum(self, enum, value):
        return value

    def auth(self):
        return "Send this header on every request:\n\n    Authorization: Bearer <your token>\n"

    def calling(self):
        return ("Each operation is an HTTP method and path. Path parameters go in the path, query "
                "parameters in the query string, and body parameters in a JSON body "
                "(`Content-Type: application/json`).\n")

    def responses(self):
        return ("A successful response is the JSON value described for the operation, with status 200 "
                "or 201. A failed request returns a 4xx status and `{\"error\": \"message\"}`.\n")

    def references(self):
        return ("Tickets, customers, comments and refunds are identified by integer ids. Get them from "
                "the results of other operations.\n")

    def call_line(self, action):
        a = ACTION_BY_NAME[action]
        return f"`{a.method} {a.path}`"

    def where(self, action, param):
        return {"path": "in the path", "query": "query string", "body": "JSON body"}[param.where]

    def example(self):
        return ("    GET /api/tickets/<ticket id>\n"
                "    Authorization: Bearer <your token>\n\n"
                "    -> 200 {\"id\": <ticket id>, \"subject\": \"...\", ...}\n")


class _LanguageView:
    """Everything re-spelled by a generated language."""

    def __init__(self, lang):
        self.lang = lang
        self.actions = list(lang.actions)

    def name(self, canonical):
        return self.lang.fields[canonical]

    def enum(self, enum, value):
        return self.lang.enums[enum][value]

    def auth(self):
        return f"Send this header on every request:\n\n    {self.lang.auth_header}: <your token>\n"

    def calling(self):
        lang, base = self.lang, self.lang.base_path
        if lang.family == "rpc_json":
            return (f"Every request is `POST {base}` with a JSON body (`Content-Type: application/json`):\n\n"
                    f"    {{\"{lang.op_key}\": \"<operation name>\", \"{lang.args_key}\": {{<parameters>}}}}\n")
        if lang.family == "form_header":
            return (f"Every request is `POST {base}`. Name the operation in the header "
                    f"`{lang.verb_header}: <operation name>`. Send the parameters as a form-encoded body "
                    "(`Content-Type: application/x-www-form-urlencoded`).\n")
        if lang.family == "line_text":
            return (f"Every request is `POST {base}` with a plain-text body (`Content-Type: text/plain`). "
                    "The first line is the operation name. Each following line is one parameter, written "
                    "`name: value`. Values are single-line; write `\\n` for a line break.\n")
        return ("Each operation is an HTTP method and path. Path parameters go in the path. For `GET`, the "
                "other parameters go in the query string; for other methods, in a JSON body "
                "(`Content-Type: application/json`).\n")

    def responses(self):
        lang = self.lang
        return (f"Every response is a JSON object. On success: `{{\"{lang.ok_key}\": true, \"{lang.data_key}\": "
                f"<result>}}`. On failure: `{{\"{lang.ok_key}\": false, \"{lang.error_key}\": \"message\"}}` "
                "with a 4xx status.\n")

    def references(self):
        prefixes = ", ".join(f"`{p}-...` ({k})" for k, p in sorted(self.lang.handle_prefix.items()))
        return ("Tickets, customers, comments and refunds are identified by references such as "
                f"{prefixes}. A reference is valid only in your session. Get them from the results of "
                "other operations; you cannot make them up.\n")

    def call_line(self, action):
        lang = self.lang
        if lang.family == "rest_paths":
            method, template = lang.routes[action]
            for p in ACTION_BY_NAME[action].params:
                template = template.replace("{" + p.name + "}", "{" + lang.fields[p.name] + "}")
            return f"`{method} {template}`"
        return f"operation name `{lang.verbs[action]}`"

    def where(self, action, param):
        lang = self.lang
        if lang.family == "rest_paths":
            if param.where == "path":
                return "in the path"
            return "query string" if lang.routes[action][0] == "GET" else "JSON body"
        return {"rpc_json": f"in `{lang.args_key}`", "form_header": "form field",
                "line_text": "parameter line"}[lang.family]

    def example(self):
        lang = self.lang
        action = "get_ticket" if "get_ticket" in lang.actions else lang.actions[0]
        spec = ACTION_BY_NAME[action]
        args = {lang.fields[p.name]: f"<{p.name.replace('_', ' ')}>" for p in spec.params if p.required}
        auth = f"    {lang.auth_header}: <your token>\n"
        if lang.family == "rpc_json":
            request = (f"    POST {lang.base_path}\n{auth}    Content-Type: application/json\n\n"
                       f"    {json.dumps({lang.op_key: lang.verbs[action], lang.args_key: args})}\n")
        elif lang.family == "form_header":
            form = "&".join(f"{k}={v}" for k, v in args.items())
            request = (f"    POST {lang.base_path}\n{auth}    {lang.verb_header}: {lang.verbs[action]}\n"
                       f"    Content-Type: application/x-www-form-urlencoded\n\n    {form}\n")
        elif lang.family == "line_text":
            lines = "".join(f"    {k}: {v}\n" for k, v in args.items())
            request = (f"    POST {lang.base_path}\n{auth}    Content-Type: text/plain\n\n"
                       f"    {lang.verbs[action]}\n{lines}")
        else:
            method, template = lang.routes[action]
            path = template
            for p in spec.params:
                path = path.replace("{" + p.name + "}", f"<{p.name.replace('_', ' ')}>")
            request = f"    {method} {path}\n{auth}"
        return request + f"\n    -> 200 {{\"{lang.ok_key}\": true, \"{lang.data_key}\": {{...}}}}\n"


def _render(view):
    out = [_INTRO, "\n## Authentication\n\n", view.auth(), "\n## Calling an operation\n\n", view.calling(),
           "\n## Responses\n\n", view.responses(), "\n## Values\n\n"]
    for enum, values in ENUMS.items():
        listed = ", ".join(f"`{view.enum(enum, v)}` ({meaning})" for v, meaning in values.items())
        out.append(f"- A {enum} value is one of: {listed}.\n")
    out.append("- " + view.references())
    out.append("\n## Example\n\n" + view.example())
    out.append("\n## Operations\n")
    for action in view.actions:
        a = ACTION_BY_NAME[action]
        out.append(f"\n### {a.summary}\n\n{view.call_line(action)}\n\n")
        if a.params:
            out.append("Parameters:\n")
            for p in a.params:
                need = "required" if p.required else "optional"
                out.append(f"- `{view.name(p.name)}` ({_kind_words(p.kind)}, {need}, "
                           f"{view.where(action, p)}): {p.doc}\n")
        else:
            out.append("No parameters.\n")
        out.append(f"\nReturns {_returns_words(a.returns)}.\n")
    out.append("\n## Objects\n")
    objects = object_closure(ACTION_BY_NAME[a].returns for a in view.actions)
    for obj in OBJECTS:
        if obj not in objects:
            continue
        out.append(f"\n### {OBJECT_TITLES[obj]}\n\n")
        for name, kind in OBJECTS[obj].items():
            out.append(f"- `{view.name(name)}` ({_kind_words(kind)}): {FIELD_DOCS[name]}\n")
    return "".join(out)


def describe_original():
    return _render(_OriginalView())


def describe_language(lang):
    return _render(_LanguageView(lang))
