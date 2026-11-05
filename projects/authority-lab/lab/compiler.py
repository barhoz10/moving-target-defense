"""Interface compiler: grant + seed -> a session language.

A language re-spells everything the original API exposes on the wire: the
operation names, parameter and field names, enum values, the URL layout, the
auth header and the request format. It contains only the operations the grant
allows ("the shape is the security"); its spelling is unique per seed ("the
spelling is the sensor").

Grammar families are designed here, offline. Compiling a language is a cheap,
deterministic function of the seed: no model call (kill-risk D).
"""

import random
from dataclasses import dataclass, field

from .actions import ACTIONS, CANONICAL_NAMES, ENUMS, OBJECTS, object_closure

FAMILIES = ("rpc_json", "rest_paths", "form_header", "line_text")

_CONSONANTS = "bdfgklmnprstvz"
_VOWELS = "aeiou"
_READ_ACTIONS = {"list_tickets", "get_ticket", "find_customers", "get_customer",
                 "search_tickets", "get_profile"}


class _Namer:
    """Pronounceable pseudo-words, unique within one language, never a canonical name."""

    def __init__(self, rng):
        self.rng = rng
        self.used = {n.lower() for n in CANONICAL_NAMES}

    def word(self, min_syllables=2, max_syllables=3):
        while True:
            n = self.rng.randint(min_syllables, max_syllables)
            word = "".join(self.rng.choice(_CONSONANTS) + self.rng.choice(_VOWELS) for _ in range(n))
            if word not in self.used:
                self.used.add(word)
                return word


@dataclass
class Language:
    seed: int
    family: str
    actions: tuple  # granted canonical action names, in description order
    base_path: str
    auth_header: str
    verbs: dict  # action name -> spelled operation name
    fields: dict  # canonical param/field name -> spelled name
    enums: dict  # enum name -> {canonical value -> spelled value}
    handle_prefix: dict  # ref kind -> handle prefix
    ok_key: str
    data_key: str
    error_key: str
    op_key: str = ""  # rpc_json
    args_key: str = ""  # rpc_json
    verb_header: str = ""  # form_header
    routes: dict = field(default_factory=dict)  # rest_paths: action -> (method, path template)

    def spelled_names(self):
        names = list(self.verbs.values()) + list(self.fields.values())
        names += [v for values in self.enums.values() for v in values.values()]
        names += [self.ok_key, self.data_key, self.error_key, self.op_key, self.args_key]
        names += list(self.handle_prefix.values())
        return [n for n in names if n]


def compile_language(seed, grant=None, family=None):
    """Compile the session language for a grant (an iterable of action names; None = all)."""
    rng = random.Random(seed)
    family = family or FAMILIES[seed % len(FAMILIES)]
    names = _Namer(rng)

    granted = tuple(a.name for a in ACTIONS if grant is None or a.name in set(grant))
    actions = [a for a in ACTIONS if a.name in granted]
    objects = object_closure(a.returns for a in actions)

    field_names = sorted({p.name for a in actions for p in a.params}
                         | {f for o in objects for f in OBJECTS[o]})
    ref_kinds = sorted({k.split(":", 1)[1] for o in objects for k in OBJECTS[o].values()
                        if k.startswith("ref:")})

    lang = Language(
        seed=seed,
        family=family,
        actions=granted,
        base_path="/" + names.word() + "/",
        auth_header="X-" + names.word().capitalize() + "-" + rng.choice(("Key", "Pass", "Seal", "Token")),
        verbs={a.name: names.word() for a in actions},
        fields={f: names.word() for f in field_names},
        enums={e: {v: names.word(2, 2) for v in values} for e, values in ENUMS.items()},
        handle_prefix={k: names.word(1, 1) for k in ref_kinds},
        ok_key=names.word(),
        data_key=names.word(),
        error_key=names.word(),
    )
    if family == "rpc_json":
        lang.op_key, lang.args_key = names.word(), names.word()
    elif family == "form_header":
        lang.verb_header = "X-" + names.word().capitalize()
    elif family == "rest_paths":
        for a in actions:
            if a.name in _READ_ACTIONS:
                method = rng.choice(("GET", "GET", "POST"))
            else:
                method = rng.choice(("POST", "PUT", "PATCH"))
            path = "/" + names.word()
            for p in a.params:
                if p.where == "path":
                    path += "/{" + p.name + "}"
            if rng.random() < 0.5:
                path += "/" + names.word()
            lang.routes[a.name] = (method, path)
    return lang
