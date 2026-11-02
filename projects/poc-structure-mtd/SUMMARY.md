# GENER.NET STRUCTURE PoC - one-page summary

> Status: PoC complete (M0-M5), 2026-11-02. Toy-scale, honest results below.
> Full numbers: `results/RESULTS.md`. Conclusions: root `CLAUDE.md` section 9 + `DECISIONS.md`.
> Code on branch `poc/m5-deception`; PR #2 (unmerged - founders merge to main).

## The idea
Use AI to regenerate a web app's internals (routes, params, structure) while keeping
behavior identical, so attacker recon "expires"; pair it with deception, isolation and a
learning loop. This PoC tests the **STRUCTURE** layer on a small vulnerable PHP+SQLite app
in an isolated Docker lab (all ports on 127.0.0.1; attacker container has no internet),
driven by an agent-team loop (`/poc-loop`: planner, builder, variant-generator, verifier,
red-team, reviewer).

## What each milestone showed
| Milestone | Tested | Result |
|---|---|---|
| **M0** | lab + differential-testing harness ("the moat") | original-vs-original = 0 diffs |
| **M1** | first LLM-regenerated variant (v1) | verified behaviorally identical (0 unexpected diffs); SQLi parameterized |
| **M2** | sqlmap vs renaming behind a stable-public-name gateway | ~0 recon protection; attacker re-maps ~60-120x faster than we regenerate |
| **M3** | per-session rotating route maps | recon expires + replay trips a wire, BUT re-map ~1 request; bug-preserving variant still exploited -> **detection, not prevention** |
| **M-ISO** | data broker + least-privilege data window | same unpatched SQLi: 6 creds leaked on full DB, **0** behind the broker -> **exploit != breach** |
| **M5a** | deception (decoys/honeytokens) + acting tripwire | catches a prober on request 1; **0 false positives / 52 legit sessions** |
| **M5c** | semantic AI-agent attacker (reasoning, not sqlmap) | mapped + dumped in ~1-req re-map, reasoned past the body-rewrite, **beelined to the vuln and never touched a decoy** (LLM-bait untested, not beaten) |
| **M5b** | 4-setup comparison (both attackers) | see below |

## The four-setup comparison (M5b) - the headline
Setups: STATIC (:8080) / DECEPTIVE (:8094) / GENERATIVE (:8092) / ALL (:8095 = isolation
+ rotation + deception). Attackers: sqlmap (egress-off container) + a semantic agent (host
loopback).

- A **reasoning attacker dumped all credentials on every full-DB setup** (STATIC, DECEPTIVE,
  GENERATIVE). Zero-exfiltration came only from the **patch** (v1) or the **broker window**
  (M-ISO :8093, ALL :8095).
- **Rotation** turned a dumb scanner's full dump into "finds the hole, loots nothing" and
  gives replay/map-sharing detection - but the semantic agent re-mapped in ~1 request.
- **Deception** burned sqlmap on its first probe, but the beeline semantic agent never
  touched bait, so it was never flagged on the exploit path.
- **The only setup where a live exploit exfiltrated NOTHING while legit users were
  unaffected is ALL (:8095) - credit to isolation, with rotation + deception as
  detection/cost around it.**

## Bottom line
Only the **patch** and the **data boundary (isolation)** actually stopped exfiltration.
The moving target is a **detection/cost** layer, not a barrier. Load-bearing layer =
isolation. Leading reframe for the pitch (`[Decided-ish]`, founders to ratify):
**"verified automatic hardening of legacy apps"** (wedge A) - regenerate to strip dangerous
patterns + insert an enforced data boundary, proven behavior-equivalent - with
rotation/deception as detection add-ons.

## Honest limits
3-route toy; data-read SQLi only; RCE/file-read foothold (the Hugging-Face path) NOT
covered (app image still ships seed creds); a 27-case fuzz suite still fingerprints variants
via error-page structure; verified equivalence at real-app scale is unproven. A harness bug
had made the M0-M3 guestbook equivalence check vacuous (now fixed).

## Suggested next steps (not started)
1. Ratify the isolation / "verified hardening" reframe with both founders.
2. Move off the toy to a real app (full DVWA / OWASP Juice Shop).
3. A crawling agent to actually test the LLM-specific honeytoken.
4. 10-15 buyer conversations: "would you run AI-rewritten code in production?"
