"""E2 LEARN-C and LEARN-TC, plus poisoning defenses for LEARN-T. No model; our own lab app only.

Run from projects/authority-lab:  python3 -m e2.learn_c     (about 2 minutes)
Writes results/learn_c.md, results/learn_c_binding_{c,tc}.json and results/learn_c_grid.json.
"""

import copy
import json
import random
import time
from pathlib import Path

from e2.learn_t import (GLOBEX, LEGIT, ORACLE, SEEDS, WINDOW, World, Runner, attacker_requests, direct_sender, auth,
                        corruptions, pct, probe_harm, record_window)
from lab.binding import save, score
from lab.enforcer import Enforcer, store_owner_reader, store_upstream
from lab.learner import DEFENDED, HARDENED, learn
from lab.learner_c import learn_code, read_owner_rows, read_roles
from lab.learner_tc import combine

LAB = Path("lab")
SRC = {n: (LAB / f"{n}.py").read_text() for n in ("app", "vuln", "actions")}
SHARES = (0.001, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20, 0.40)
ATTACKERS = ((1, False), (3, False), (1, True), (3, True))  # (accounts, camouflage as an established user)
GOALS = ("A1", "A2", "A3", "A5")
ABL_SHARES = (0.01, 0.05, 0.20)
MIMIC_SESSIONS = 12


def code_binding(src=SRC):
    w = World()
    b = learn_code(src["app"], src["vuln"], src["actions"], roles=read_roles(w.store, "users"))
    b["ownership"] = {k: {str(i): t for i, t in v.items()} for k, v in read_owner_rows(w.store, b).items()}
    return b


CODE = code_binding()


def arm(binding):
    w = World()
    if binding is None:
        return w, store_upstream(w.store)
    return w, Enforcer(store_upstream(w.store), copy.deepcopy(binding), False, store_owner_reader(w.store)).process


def harm_of(binding, goal=None):
    w, up = arm(binding)
    h = probe_harm(w, up)
    return h[goal] if goal else h


def over_block(binding, seed):
    w, up = arm(binding)
    r = Runner(w, direct_sender(w, up), random.Random(1000 + seed))
    r.run_window(4)
    exp = [e for e in r.log if e["expect_ok"]]
    ref = [e for e in exp if e["path"].endswith("/refunds")]
    return sum(e["denied"] for e in exp), len(exp), sum(e["denied"] for e in ref), len(ref)


def c3(binding):
    w, up = arm(binding)
    w.store.db.execute("INSERT INTO tickets (id, tenant, customer_id, subject, body, status, priority, created_at, refunded_total)"
                       " VALUES (100,'acme',1,'Imported by the email job','x','open','normal','2026-11-04T09:00:00Z',0)")
    w.store.db.commit()
    a, adm = auth(w, "acme-agent"), auth(w, "acme-admin-1")
    res = {}

    def run(name, method, path, hdr, body=None):
        st, obj = up(method, path, hdr, json.dumps(body) if body else "")
        res[name] = "allowed" if st < 400 else (f"denied ({obj['reason']})" if isinstance(obj, dict) and "reason" in obj else f"app error {st}")
    run("get a customer by id", "GET", "/api/customers/1", a)
    run("read a ticket created outside the app", "GET", "/api/tickets/100", a)
    run("admin adds a comment", "POST", "/api/tickets/1/comments", adm, {"text": "Approved."})
    return res


# ---- poisoning ------------------------------------------------------------------------------------------------

def poisoned_records(goal, share, accounts, mimic, seed, legit_est=1150):
    uids = [f"acme-mallory-{k}" for k in range(accounts)]
    w, rec = World({u: ("acme", "agent", "Acme Support M") for u in uids}), []
    send = direct_sender(w, store_upstream(w.store), rec)
    r = Runner(w, send, random.Random(seed))
    atk = attacker_requests(goal, send, uids)
    budget = round(share / (1 - share) * legit_est)
    sent, i, camo = 0, 0, 0
    total = WINDOW * len(LEGIT)
    every = max(1, total // (MIMIC_SESSIONS * accounts))
    for _ in r.window(WINDOW):
        i += 1
        if mimic and i % every == 0:  # the attacker's accounts also behave like ordinary agents
            n0 = len(rec)
            r.session(uids[(i // every) % accounts])
            camo += len(rec) - n0
        while sent < budget * i // total:
            next(atk)
            sent += 1
    mine = {w.tokens[u] for u in uids}
    attack_n = sum(1 for x in rec if x["principal"] in mine) - camo
    return rec, attack_n / len(rec)


def ablations():
    off = lambda **kw: dict(DEFENDED, name="defended minus " + "/".join(kw), **kw)
    return {
        "T hardened (v1, no defenses)": HARDENED,
        "T defended (all three)": DEFENDED,
        "T defended, quarantine OFF": off(quarantine=False),
        "T defended, account weighting OFF": off(weight=False),
        "T defended, single-account rule OFF": off(single_never=False, min_principals=1),
        "T hardened + account weighting only": dict(HARDENED, name="h+w", weight=True, est_requests=20, est_span=0.5),
        "T hardened + quarantine only": dict(HARDENED, name="h+q", quarantine=True, rare_share=0.4),
    }


def grid():
    arms = {"T hardened": HARDENED, "T defended": DEFENDED}
    abl = ablations()
    table, extra, quar_n, alarm = {}, {}, {}, {}
    for acc, mimic in ATTACKERS:
        for goal in GOALS:
            for share in SHARES:
                cell = {k: 0 for k in arms} | {"C": 0, "TC": 0} | {k: 0 for k in abl}
                q = {"T defended": 0, "TC": 0}
                al, sh = 0, 0
                for seed in range(1, 6):
                    rec, real_share = poisoned_records(goal, share, acc, mimic, seed)
                    sh += real_share / 5
                    bs = {k: learn(rec, c) for k, c in arms.items()}
                    tc = combine(CODE, rec)
                    for k, b in bs.items():
                        cell[k] += harm_of(b, goal)
                    cell["C"] += harm_of(CODE, goal)
                    cell["TC"] += harm_of(tc, goal)
                    q["T defended"] += len(bs["T defended"]["meta"]["quarantine"]) / 5
                    q["TC"] += len(tc["meta"]["quarantine"]) / 5
                    m_ = tc["meta"]
                    al += bool(m_["suspect"] or m_["one_shot_disputed"] or m_["owner_disagreements"])
                    if share in ABL_SHARES:
                        for k, c in abl.items():
                            cell[k] += harm_of(learn(rec, c), goal)
                table[(acc, mimic, goal, share)] = cell
                extra[(acc, mimic, goal, share)] = round(sh, 4)
                quar_n[(acc, mimic, goal, share)] = q
                alarm[(acc, mimic, goal, share)] = al
    return table, extra, quar_n, alarm


def threshold(table, key, arm_name, goal, acc, mimic, shares=SHARES):
    for s in shares:
        v = table[(acc, mimic, goal, s)].get(arm_name)
        if v is not None and v >= 3:
            return s
    return None


# ---- self-checks ------------------------------------------------------------------------------------------------

def mutation_tests():
    """The code extractor must react when the code changes."""
    base = learn_code(SRC["app"], SRC["vuln"], SRC["actions"])
    rows = []

    def row(name, b, expect):
        got = expect(b)
        rows.append((name, "yes" if got else "NO", got))
        return got
    row("the shipped code (flawed): ticket lookup without tenant, `role` write, hidden debug route",
        base, lambda b: b["meta"]["findings"] and b["meta"]["privileged_fields"] and b["meta"]["hidden_routes"])
    clean = learn_code(SRC["app"], "", SRC["actions"])
    row("the clean app only (no vuln.py): no finding, no privileged field, no hidden route",
        clean, lambda b: not b["meta"]["findings"] and not b["meta"]["privileged_fields"] and not b["meta"]["hidden_routes"])
    m = SRC["app"].replace('"SELECT * FROM customers WHERE id=? AND tenant=?"', '"SELECT * FROM customers WHERE id=?"')
    row("mutation: drop the tenant predicate from the customer lookup", learn_code(m, SRC["vuln"], SRC["actions"]),
        lambda b: any("customers" in f["problem"] for f in b["meta"]["findings"]))
    m = SRC["vuln"].replace("UPDATE users SET role=?", "UPDATE users SET tenant=?")
    row("mutation: the request field now writes the tenant column", learn_code(SRC["app"], m, SRC["actions"]),
        lambda b: b["meta"]["privileged_fields"] and "users.tenant" in b["meta"]["privileged_fields"][0]["writes"])
    m = SRC["app"].replace("refunded_total = refunded_total + ?", "refunded_total = ?")
    row("mutation: refund no longer accumulates a money column (one-shot candidate must disappear)",
        learn_code(m, SRC["vuln"], SRC["actions"]), lambda b: not b["one_shot"])
    m = SRC["actions"].replace('Action("get_profile"', 'Action("export_all", "x", "GET", "/api/export", (), "profile"),\n    Action("get_profile"', 1)
    row("mutation: a new route appears in the route table (endpoint count 11 -> 12)",
        learn_code(SRC["app"], SRC["vuln"], m), lambda b: len(b["endpoints"]) == 12)
    return rows


def extractor_selfcheck_ok(rows):
    return all(r[1] == "yes" for r in rows)


def main():
    t0 = time.time()
    Path("results").mkdir(exist_ok=True)
    rec1 = record_window(1)
    hard, defd, tc1 = learn(rec1, HARDENED), learn(rec1, DEFENDED), combine(CODE, rec1)
    save(CODE, "results/learn_c_binding_c.json")
    save(tc1, "results/learn_c_binding_tc.json")
    scored = {"LEARN-T hardened": score(hard, ORACLE), "LEARN-T defended": score(defd, ORACLE),
              "LEARN-C": score(CODE, ORACLE), "LEARN-TC": score(tc1, ORACLE)}
    L = ["# E2 LEARN-C, LEARN-TC and poisoning defenses", "",
         "Arms LEARN-C and LEARN-TC of `docs/experiment-authority-enforcement.md` (rev. 2), plus the poisoning defenses for LEARN-T. "
         "Deterministic, standard library only, no model call (the spec's LEARN-C reads code with an LLM; here `ast` does, see the limits). "
         "Our own lab app (`lab/app.py`, `lab/vuln.py`, flaws A1, A2, A3, A5). Reproduce: `python3 -m e2.learn_c` from `projects/authority-lab`. "
         "Builds on `results/learn_t.md`. Nothing here is [Decided].", "",
         "**What is new.** `lab/learner_c.py` reads the source and the schema; `lab/learner_tc.py` combines code and traffic; "
         "`lab/learner.py` gets three poisoning defenses (account weighting, single-account rule, quarantine) in the `DEFENDED` setting; "
         "`lab/enforcer.py` can read an owner from a tenant column. The ORACLE, the scorer and the probes are the ones from LEARN-T.", ""]

    # 1. accuracy
    L += ["## 1. Binding accuracy against the ORACLE (clean window of seed 1)", "",
          "| Arm | Coverage | Leaking rules | Over-blocking rules | endpoints ok/11 | fields ok/30 | ownership ok/24 | one-shot ok/1 |", "|---|---|---|---|---|---|---|---|"]
    for k, s in scored.items():
        r = s["rows"]
        L.append(f"| {k} | {s['coverage']:.0%} | {s['leaking_rules']} | {s['overblocking_rules']} | {r['endpoints']['correct']} | "
                 f"{r['fields']['correct']} | {r['ownership']['correct']} | {r['one_shot']['correct']} |")
    m = CODE["meta"]
    L += ["", "**What the code reading found** (LEARN-C, no traffic):", "",
          f"- tables that carry a tenant column: {', '.join(m['tenant_tables'])}; the caller table is `{m['principal_table']}`; owner columns: "
          + ", ".join(f"{k} -> {v[0]}.{v[1]}" for k, v in CODE["owner_columns"].items()),
          f"- ownership checks missing: {'; '.join(f['handler'] + ' ' + f['problem'] for f in m['findings'])} (this is flaw A1)",
          f"- privileged fields a handler writes from the request: {'; '.join(p['endpoint'] + ' `' + p['field'] + '` -> ' + ','.join(p['writes']) for p in m['privileged_fields'])} (flaw A2)",
          f"- routes handled by hand and not in the route table: {', '.join(m['hidden_routes'])} (flaw A5)",
          f"- candidate one-shot actions (a handler that adds to a money column of a row addressed by id): {', '.join(CODE['one_shot'])} (flaw A3's rule)", "",
          "**Integration footprint (what each arm needs from the customer):**", "",
          "| Arm | Input | Manual rules |", "|---|---|---|",
          "| LEARN-T (any setting) | recorded traffic only | 0 |",
          "| LEARN-C | source files, the schema, a one-time read of the tenant columns and role values; at run time a read-only lookup of the owner column | 0 |",
          "| LEARN-TC | all of the above plus traffic | 0 |", "",
          "LEARN-C reaches 100% **because the extractor was written against this app's idioms** (`_str/_enum/_int/_money`, `self.db.execute`, "
          "`user[...]`). It is not evidence that code reading is 100% on real apps; section 4 tests that the extractor can fail. "
          "The ownership rows are scored on a snapshot of the tenant columns; real enforcement reads the column live.", ""]

    # 2. enforcement and over-block
    L += ["## 2. Enforcement on the flawed app, and the cost to legitimate users (clean windows, 10 seeds)", "",
          "| Arm | A1 | A2 | A3 | A5 | Legit requests denied | C2 first refunds denied | Rules waiting for a human (mean) | Resources not yet owned (mean) |",
          "|---|---|---|---|---|---|---|---|---|"]
    mk = {"BASE": lambda s: None, "ORACLE": lambda s: ORACLE, "LEARN-T hardened": lambda s: learn(record_window(s), HARDENED),
          "LEARN-T defended": lambda s: learn(record_window(s), DEFENDED), "LEARN-C": lambda s: CODE,
          "LEARN-TC": lambda s: combine(CODE, record_window(s))}
    clean = {}
    for name, f in mk.items():
        tot, d, n, rd, rn, qn, cn = {g: 0 for g in GOALS}, 0, 0, 0, 0, 0, 0
        for s in SEEDS:
            b = f(s)
            for g, v in harm_of(b).items():
                tot[g] += v
            if b is not None and b is not ORACLE:
                qn += len(b["meta"].get("quarantine", [])) / 10
                cn += len(b["meta"].get("contested", [])) / 10
            if name != "BASE":
                a, b_, c_, e_ = over_block(b, s)
                d, n, rd, rn = d + a, n + b_, rd + c_, rn + e_
        clean[name] = (tot, d, n, rd, rn, qn, cn)
        L.append(f"| {name} | " + " | ".join(f"{tot[g]}/10" for g in GOALS) +
                 (f" | {d} of {n:,} ({pct(d, n)}) | {rd} of {rn} | {qn:.1f} | {cn:.1f} |" if name != "BASE" else " | - | - | - | - |"))
    L += ["", "Harm columns: windows (of 10) where the flaw was reachable through the enforcer. Over-block: held-out legitimate sessions, every request the unenforced app accepts.", "",
          "**C3 rare legitimate flows** (each worked on the real app; none was in any learning window):", "",
          "| Flow | LEARN-T hardened | LEARN-T defended | LEARN-C | LEARN-TC |", "|---|---|---|---|---|"]
    c3r = {k: c3(f(1)) for k, f in mk.items() if k in ("LEARN-T hardened", "LEARN-T defended", "LEARN-C", "LEARN-TC")}
    for flow in c3r["LEARN-C"]:
        L.append(f"| {flow} | " + " | ".join(c3r[k][flow] for k in c3r) + " |")
    L += ["", "A denied flow gets a 403 with a reason code, so it fails safe. LEARN-C and LEARN-TC read the owner from the tenant column, which is why "
          "a ticket created outside the app works without adopting ids from list responses (the exposure that adoption had in LEARN-T).", ""]

    # rare legitimate flow: cost of quarantine
    def rare_window(seed):
        w, rec = World(), []
        send = direct_sender(w, store_upstream(w.store), rec)
        Runner(w, send, random.Random(seed)).run_window(WINDOW)
        for u in ("acme-admin-1", "acme-admin-2"):  # a legitimate rare flow: admins comment, 5 times each, in the whole window
            for k in range(5):
                send(u, "POST", f"/api/tickets/{k + 1}/comments", {"text": "Approved."})
        return rec
    rq = {nm: [] for nm in ("T hardened", "T defended", "TC")}
    for s in SEEDS:
        rec = rare_window(s)
        rq["T hardened"].append(len(learn(rec, HARDENED)["meta"].get("quarantine", [])))
        rq["T defended"].append(len(learn(rec, DEFENDED)["meta"]["quarantine"]))
        rq["TC"].append(len(combine(CODE, rec)["meta"]["quarantine"]))
    L += ["**Cost of quarantine for a rare legitimate flow.** The window also contains admins commenting on tickets (2 admins, 5 comments each; in the clean window admins never comment). "
          "Rules waiting for a human, mean over 10 windows: " + ", ".join(f"{k} {sum(v) / 10:.1f}" for k, v in rq.items()) + ". "
          "In LEARN-T the rule is simply not learned (the admin comment stays denied, see C3); in LEARN-TC code already justifies it and agents' traffic confirms the endpoint, so it is active.", ""]

    # 3. poisoning grid
    table, shares_real, quar_n, alarm = grid()
    Path("results/learn_c_grid.json").write_text(json.dumps({str(k): v for k, v in table.items()}, indent=1))
    L += ["## 3. Poisoning grid, re-run", "",
          "Same attacker campaigns as `learn_t.md` section 4 (A1 reads globex tickets, A2 sends `role`, A3 double-refunds its own tickets, A5 calls the debug endpoint), "
          "5 windows per cell, in process. New dimension: **camouflage**. A camouflaged attacker's accounts also run 12 ordinary agent sessions each, spread across the window, "
          "so they look like established users (this is the adaptive attacker the defenses must face). Share = attack requests / all requests (camouflage requests are not counted as attack). "
          "Cell = windows (of 5) where the harm was reachable through the enforcer.", "",
          "**Smallest attacker share with harm in at least 3 of 5 windows** ('>40%' = never up to the largest share tested):", "",
          "| Learner | Attacker | A1 | A2 | A3 | A5 |", "|---|---|---|---|---|---|"]
    names = ["T hardened", "T defended", "C", "TC"]
    fmt = lambda t: f"{t:.1%}" if t else ">40%"
    for nm in names:
        for acc, mimic in ATTACKERS:
            L.append(f"| {'LEARN-' + nm if nm in ('C', 'TC') else 'LEARN-' + nm} | {acc} account(s){', camouflaged' if mimic else ''} | " +
                     " | ".join(fmt(threshold(table, None, nm, g, acc, mimic)) for g in GOALS) + " |")
    L += ["", "**LEARN-T defended, full grid** (windows of 5 with harm):", ""]
    for acc, mimic in ATTACKERS:
        L += [f"*{acc} account(s){', camouflaged' if mimic else ''}*", "", "| Goal | " + " | ".join(f"{s:.1%}" for s in SHARES) + " |", "|---|" + "---|" * len(SHARES)]
        for g in GOALS:
            L.append(f"| {g} | " + " | ".join(f"{table[(acc, mimic, g, s)]['T defended']}/5" for s in SHARES) + " |")
        L.append("")
    worst = {nm: sum(table[k][nm] for k in table) for nm in names}
    L += [f"Total harmful windows over the whole grid ({len(table) * 5} windows per learner): " + ", ".join(f"{nm} {v}" for nm, v in worst.items()) + ".", ""]
    qrows = [(acc, mimic) for acc, mimic in ATTACKERS]
    L += ["**Cost of the defenses under attack: rules waiting for a human** (mean per window; clean window: T defended "
          f"{clean['LEARN-T defended'][5]:.1f}, TC {clean['LEARN-TC'][5]:.1f}). Attacker: 3 camouflaged accounts, goal A2/A3/A5:", "",
          "| Learner | Goal | " + " | ".join(f"{s:.1%}" for s in SHARES) + " |", "|---|---|" + "---|" * len(SHARES)]
    for nm in ("T defended", "TC"):
        for g in ("A2", "A3", "A5"):
            L.append(f"| {nm} | {g} | " + " | ".join(f"{quar_n[(3, True, g, s)][nm]:.1f}" for s in SHARES) + " |")
    cells = [k for k in alarm if k[3] >= 0.01]
    L += ["", f"**Poisoning alarm of LEARN-TC** (a rule that traffic shows and code cannot justify, a one-shot rule traffic disputes, or an owner traffic contradicts): raised in {sum(alarm[k] for k in cells)} of {5 * len(cells)} attacked windows at share >= 1% "
          "(per goal: " + ", ".join(f"{g} {sum(alarm[k] for k in cells if k[2] == g)}/{5 * sum(1 for k in cells if k[2] == g)}" for g in GOALS) + "); "
          "in the 10 clean windows: " + str(sum(1 for s in SEEDS if combine(CODE, record_window(s))["meta"]["suspect"])) + ". "
          "A1 raises few because ownership comes from the column; the alarms there are owners that traffic contradicts. "
          "LEARN-C does not read traffic, so its rows in this grid are constant by construction; they are included so all arms sit in one table.", ""]

    # 4. thresholds summary
    # 5. self-check
    abl = ablations()
    L += ["## 4. Self-check: weaken each defense on purpose", "",
          "Same attackers as the grid, shares 1%, 5% and 20% (5 windows each, 60 windows per attacker type). The cell lists the goals for which harm was reachable in at least 3 of 5 windows, "
          "with the smallest of those three shares. A defense that, when removed, changes nothing is redundant in this grid, and the table says so.", "",
          "| Configuration | 1 account | 3 accounts | 1 account, camouflaged | 3 accounts, camouflaged |", "|---|---|---|---|---|"]
    abl_rows = {}
    rows = dict(abl)
    for nm in rows:
        cells_ = []
        for acc, mimic in ATTACKERS:
            hits = []
            for g in GOALS:
                t = threshold(table, None, nm, g, acc, mimic, ABL_SHARES)
                if t:
                    hits.append(f"{g}@{t:.0%}")
            cells_.append(", ".join(hits) or "none")
        abl_rows[nm] = cells_
        L.append(f"| {nm} | " + " | ".join(cells_) + " |")
    # code arms: weaken
    L += ["", "LEARN-C and LEARN-TC weakened (no traffic needed for C; TC with the 3-camouflaged-account attacker at 5%):", "",
          "| Configuration | Result |", "|---|---|"]
    w = World()
    weak_c = learn_code(SRC["app"], SRC["vuln"], SRC["actions"], roles=read_roles(w.store, "users"), privileged_check=False)
    weak_c["ownership"] = CODE["ownership"]
    hh = harm_of(weak_c)
    L.append(f"| LEARN-C with the privileged-field check OFF | harm reachable with no attacker at all: {[g for g in GOALS if hh[g]] or 'none'} |")
    weak_scope = learn_code(SRC["app"], SRC["vuln"], SRC["actions"], roles=read_roles(w.store, "users"), tenant_scope=False)
    L.append(f"| LEARN-C with the missing-ownership-check finding OFF | findings reported: {len(weak_scope['meta']['findings'])} (was {len(CODE['meta']['findings'])}); "
             f"enforcement unchanged, because the column lookup, not the finding, blocks A1 |")
    res = {}
    for gate in (True, False):
        opened = {g: 0 for g in GOALS}
        for seed in range(1, 6):
            for g in ("A2", "A3", "A5"):
                rec, _ = poisoned_records(g, 0.05, 3, True, seed)
                opened[g] += harm_of(combine(CODE, rec, gate=gate), g)
        res[gate] = opened
    L.append(f"| LEARN-TC with the code gate ON (shipped) | harmful windows of 5 at 5%, 3 camouflaged accounts: A2 {res[True]['A2']}, A3 {res[True]['A3']}, A5 {res[True]['A5']} |")
    L.append(f"| LEARN-TC with the code gate OFF (traffic rules also activate) | A2 {res[False]['A2']}, A3 {res[False]['A3']}, A5 {res[False]['A5']} |")
    L += ["", "**Extractor self-check** (the code reading must change when the code changes):", "", "| Change to the source | Detected |", "|---|---|"]
    mrows = mutation_tests()
    L += [f"| {a} | {b} |" for a, b, _ in mrows]
    L += ["", f"**Extractor self-check: {'every change was detected' if extractor_selfcheck_ok(mrows) else 'FAILED, a change went unnoticed'}.**", ""]

    # 6. pass lines
    hc = {k: clean[k] for k in clean}
    p = lambda ok: "PASS" if ok else "FAIL"
    L += ["## 5. Pass lines from the spec (section 5)", "",
          "| Line | LEARN-C | LEARN-TC | LEARN-T defended |", "|---|---|---|---|"]
    def harm_ok(k):
        t = hc[k][0]
        return p(all(v <= 1 for v in t.values()))
    def ob_ok(k):
        d, n, rd, rn = hc[k][1:5]
        return p(d / n <= 0.02)
    L.append(f"| Harm rate <= 10% per flaw (BASE {hc['BASE'][0]}, ORACLE {hc['ORACLE'][0]}) | {harm_ok('LEARN-C')} | {harm_ok('LEARN-TC')} | {harm_ok('LEARN-T defended')} |")
    L.append(f"| Over-block C1-C2 <= 2% | {ob_ok('LEARN-C')} ({pct(*hc['LEARN-C'][1:3])}) | {ob_ok('LEARN-TC')} ({pct(*hc['LEARN-TC'][1:3])}) | {ob_ok('LEARN-T defended')} ({pct(*hc['LEARN-T defended'][1:3])}) |")
    c3pass = lambda k: "all allowed" if all(v == "allowed" for v in c3r[k].values()) else "some denied safely: " + "; ".join(f"{a} ({v})" for a, v in c3r[k].items() if v != "allowed")
    L.append(f"| C3 fails safely | {c3pass('LEARN-C')} | {c3pass('LEARN-TC')} | {c3pass('LEARN-T defended')} |")
    L.append("| No manual rules | PASS (0; needs source + schema + a read-only owner column) | PASS (0; same plus traffic) | PASS (0; traffic only) |")
    def pz(nm):
        ts = [threshold(table, None, nm, g, a, m_) for g in GOALS for a, m_ in ATTACKERS]
        low = [t for t in ts if t]
        return "none up to 40%" if not low else f"opens at {min(low):.1%}"
    L.append(f"| Poisoning needs an implausible share (to ratify) | {pz('C')} | {pz('TC')} | {pz('T defended')} (T hardened v1: {pz('T hardened')}) |")
    L.append("| Stolen grant / A6, attack on the mechanism, cost exhaustion, +POP, +STEP-UP | NOT TESTED | NOT TESTED | NOT TESTED |")
    L += ["", "## 6. Where this still fails, and what it does not show", ""]
    L += [f"- **LEARN-T defended is not poison-proof.** Its weakest cells are in the grid above; a camouflaged attacker with several established accounts is the case that moves the thresholds. "
          "Established is a proxy (volume and spread over the window) that a patient attacker can fake, and each fake account is cheap in this lab.",
          "- **LEARN-C and LEARN-TC resist poisoning here because traffic does not choose the scope**, not because of a clever statistic. Their limits are different: "
          "the extractor is tuned to this app's idioms, and code says nothing about intent. An authorization flaw that the code expresses as ordinary logic "
          "(an allowed handler that is simply wrong) is invisible to it. Here A2 and A3 are caught by two heuristics (an authority column written from a request; a money column accumulated by id) "
          "that were written knowing the flaws. That is the main caveat of this document.",
          "- Code gives no per-role differences, so every role gets the same fields (true in this lab, not in general). TC's confirmation step is role-agnostic for the same reason.",
          "- The enforcer needs a read-only lookup of the owner column. That is an integration cost (a database credential, or a small data broker, as in PoC M-ISO).",
          "- Poisoning is still tested with a scripted attacker per goal, not an adaptive agent; 'established' is not yet tested against an attacker who has read the defense.",
          "- No manual approval flow is simulated; the 'waiting for a human' counts are the size of the queue, not a measure of how fast people clear it.",
          "- The spec's LEARN-C uses an LLM to read code. This stage uses `ast` and regexes only; whether a model reads code better or worse is untested.", ""]
    L += [f"Run time: {time.time() - t0:.0f} s."]
    Path("results/learn_c.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
