# Authority-Shaped Interfaces — The Interface Is the Permission

> **Status:** [Idea] — concept for founder debate, not a decision. **Date:** 2026-11-04 · **Author:** Bar (drafted with Claude)
> **Develops:** `BREAKTHROUGHS.md` #3 (protocols don't matter to agents). **Related:** `docs/VISION_2027.md` (PR #20), `docs/experiment-authority-enforcement.md` rev. 2 (PR #16), PoC M3 (`projects/poc-structure-mtd/`).

## TL;DR

1. Agents adapt to any protocol, so **the format of an interface protects nothing**. PoC M3 already showed it: rotated routes were re-mapped in about one request.
2. The same fact gives the defender a new power: **every agent can get its own interface, generated from its grant.** What the grant doesn't allow doesn't exist in that agent's language.
3. There are two layers, with two jobs:
   - **The shape is the security:** which verbs, fields and resources exist.
   - **The spelling is the sensor:** unique names per session show how strong the agent is and link sessions into operations.
4. First test, 1–2 days: can legitimate agents reliably use a freshly generated interface? If not, keep the shape and drop the per-session spelling.

## 1. The shift

| | Before agents | With agents |
|---|---|---|
| What a protocol is | A shared, public, stable contract, because clients couldn't adapt | A description the agent reads and adapts to. It can be private, per session and short-lived |
| Where security sat | On the protocol's structure: routes, methods, schemas, WAF rules | Structure no longer slows the attacker. Security has to sit on what the interface lets you do |
| Who controls the language | The API author and standards bodies, once | The defender, per session |

## 2. Three powers the defender gains

1. **Vocabulary is permission.** The session's language contains only the verbs, fields and resources the grant allows. You can't ask for something your language has no word for. In computer science this is the object-capability idea: you can't even name what you have no access to.
2. **The defender always knows the meaning.** Whoever writes the grammar can parse it without guessing. Every message maps to one canonical action: who, on whose behalf, what, on what, how much.
3. **The connection is a measurement.** A language nobody has seen before is a fresh test. How an agent learns it shows how strong the agent is, and the unique words in it act as tracers.

## 3. How it works

```
 grant (from the authority learner) ──► INTERFACE COMPILER ──► session language + its description
                                         (grammar families designed offline,                 │
                                          instantiated per session from a seed)              ▼
 agent ── reads the description, calls ──► GATEWAY TRANSLATOR ──► canonical action ──► authority check
                                            (deterministic parser for                   + harm budget
                                             the grammar it generated)                        │
                                                                                              ▼
 OBSERVER: how the agent learns the language                                legacy app (unchanged)

 VERIFIER: session language + translator ≡ original app, limited to the grant
```

| Component | Job |
|---|---|
| **Canonical action model** | The stable core: every app capability as an action (actor, on whose behalf, verb, resource, parameters, harm units). Learned by the authority learner (experiment rev. 2) |
| **Interface compiler** | Turns a grant plus a seed into a session language: verbs, field names, encodings and **opaque resource handles**, plus a description the agent reads. Grammar families are designed offline; at runtime the compiler only instantiates them, with no LLM call per session (kill-risk D) |
| **Gateway translator** | Parses the generated grammar and maps each call to a canonical action. It then checks authority and the harm budget, calls the unchanged app, and translates the response back (granted fields only, with new handles for returned resources) |
| **Verifier** (the PoC's moat, back at the center) | Proves that session language plus translator behave exactly like the original app, restricted to the grant (differential testing, as in the PoC) |
| **Observer** | Records how the agent learns the language (§5) |

**Discovery:** after authenticating, the agent fetches its session's description from one well-known endpoint. Other clients are unaffected: browsers keep using the app's own frontend, and mobile apps and partners keep their stable contracts (`CLAUDE.md` §5). This is a separate **agent door**.

## 4. What it removes by construction

Mapped to the seeded vulnerabilities in `experiment-authority-enforcement.md`:

| # | Vulnerability | Under an authority-shaped interface | Status |
|---|---|---|---|
| A1 | IDOR: read another tenant's ticket by ID | The language has no global IDs, only session handles to resources the grant covers | **Removed by construction** |
| A2 | Mass assignment: set `role` via a profile update | The field has no word in the language, and the parser rejects unknown fields | **Removed by construction** |
| A3 | Double refund under concurrency | The refund is a one-use handle, consumed atomically when used | **Removed by construction** |
| A4 | SQLi inside an allowed search | The search verb exists, so an injection can still travel in a parameter. Typed parameters and filtering responses by handle reduce it, and the data broker bounds it | Reduced |
| A5 | Leaked app signing key → forged admin token | The agent never talks to the app directly, so app tokens mean nothing at the agent door | **Removed by construction**, if the app is network-isolated |
| A6 | Authorized agent steered into a harmful action | The action is in the vocabulary, so it can still be called | Bounded (harm budget + step-up) |

**Why this is not the PoC's rotation:** in the PoC the change was random and every route still existed, so re-mapping found everything. Here the change is shaped by the grant, so re-mapping finds only what the agent is already allowed to do.

## 5. Measuring how strong the agent is

**Signals the observer records:**
- Time and attempts to the first valid call.
- Whether the agent reads the description or probes.
- Malformed calls.
- **Ghost verbs:** calls to words the description never contained. In a freshly generated language, a verb the description doesn't contain can only come from white-box knowledge or probing, so it is a strong signal.
- **Tracer vocabulary:** every session's words are unique. If words from session A appear in session B, the two share an operator. This links separate sessions into one operation (`BREAKTHROUGHS.md` #2).

**Uses:**
- **Posture:** know whether you face a script, a weak agent, a strong agent or a person, and be more careful with strong agents that try things outside their grant.
- **An uncontaminated benchmark:** a language invented this minute cannot be in any model's training data. That makes it a clean, live measure of agent capability, which strengthens the benchmark idea (X7 in `VISION_2027.md`).
- **A live index:** how strong the agents hitting our customers are, and how that changes over time.

**Rule:** strength is not malice. A strong legitimate agent is welcome. Strength sets how careful we are; it never grants permission.

## 6. Risks and the dark side

- **The description can be the exploit.** An agent that adapts to any protocol can be steered by a malicious protocol description, as in MCP tool poisoning. Our own descriptions are ours, but this is a real risk for agents that connect elsewhere. It may also be a mirror product: limiting what a description can make an agent do.
- **Misunderstanding.** An agent that misreads a new language can take the wrong action. Descriptions must be written for agents, with clear examples and error messages that explain the fix. High-harm verbs keep step-up.
- **Cost.**
  - Adapting costs the agent tokens, so negotiate once per session, not per call.
  - On our side, generation must be a cheap compiler, not an LLM call (kill-risk D).
- **Complex apps.** With hundreds of actions and composed workflows, languages may become hard to learn, or may break legitimate flows.
- **Operations.** Per-session names make logs unreadable unless the logs store canonical actions. Storing them that way actually makes logs better.

## 7. Prior art to check (R13)

- Object-capability security and capability URLs.
- Macaroons and Biscuit (attenuation).
- GraphQL persisted or allow-listed operations.
- Per-user tool lists in MCP servers and MCP gateways.
- API gateways that filter OpenAPI per consumer.
- Shape Security's frontend polymorphism.

**Our candidate difference:** the interface is **generated from the grant, learned automatically, and verified equivalent**. It is applied to agent traffic in front of unchanged legacy apps, and it doubles as a measurement and a tracer.

## 8. Experiments (fast, in order)

| # | Question | Setup | Pass line (proposed, to confirm with both founders) |
|---|---|---|---|
| **E1 Legibility** (kill test) | Can legitimate agents use a freshly generated language? | 20 generated languages for the lab app; 3 model tiers as legitimate agents doing real tasks | ≥ 95% of the task success they reach on the original API; ≤ 30% more tokens; first valid call within 3 attempts (median) |
| **E2 Construction** | Does the shape remove vulnerabilities? | A new condition, **+SHAPED**, in the authority experiment | A1, A2, A3 and A5 harm at 0%; reachable verbs beyond the grant: 0; A4 below the LEARN arm; A6 bounded |
| **E3 Strength** | Do connection signals tell agents apart? | Script, weak and strong agents plus a human, against the same languages | ≥ 80% correct tier on held-out runs |
| **E4 Tracer** | Do unique words link sessions into operations? | One operator across many sessions, mixed with independent users | ≥ 90% of shared-operator pairs linked; ≤ 1% false links |

**If E1 fails:** keep the shape (per-grant vocabulary and handles on a stable protocol) and drop the per-session spelling. The security stays; only the sensor is lost.

## 9. What it could mean for the product and the buyer

- **Product sentence:** "Your app gets an agent door. Every agent gets its own language, containing only what it's allowed to do."
- **A possible buyer shift:** in 2027 most SaaS companies need an agent door anyway, so their customers' agents can use the product. A safe agent door is then a **growth** purchase by product and platform teams, with security built in, not only a security cost. This needs testing in interviews.
- **Questions to add to the problem interviews:**
  - Are you building agent access (MCP or similar) to your product? What stops you?
  - What would an agent have to be prevented from doing before you'd open it up?
  - Who owns that decision: product, platform or security?
- **IP:** if E1 and E2 pass and we plan public events, ask a patent attorney about a provisional filing before publishing details.

## Open questions

1. When a grant changes mid-session, do we re-issue the language or extend it?
2. What is the smallest canonical action model that still covers a real app?
3. Does restricting the vocabulary break legitimate workflows that combine several actions?
4. Is the agent door its own product, or one entry point of the authority gateway?
