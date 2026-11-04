# 2027 Sketch — The Agent Internet, Its Attacks, Our Defense, and the Front-Page Moment

> **Status:** [Idea] — a forward sketch for founder debate, not a forecast we stand behind and not a decision. **Date:** 2026-11-04 · **Author:** Bar (drafted with Claude)
> **Builds on:** `BREAKTHROUGHS.md` (#2: the adversary runs cyber operations), `docs/PROBLEM.md` v2 (PR #18), `docs/cost-baseline-literature.md` §8 (cost forecast), `docs/experiment-authority-enforcement.md` rev. 2 (PR #16).
> **Labels:** **[Trend]** = extrapolated from a published trend · **[Bet]** = our assumption · **[Proposal]** = what we would build or do.

## TL;DR

1. **The internet of 2027 is used by agents acting on someone's behalf.** The big change is not new websites; it is that most actions arrive with **delegated authority** from a person or a company.
2. **The 2027 attacker runs an operation, not an exploit.** Cheap AI runs research → targeting → access → lateral movement → harm, often by **borrowing** an agent's valid authority instead of breaking in.
3. **The defense that still works is a boundary on what each actor may do**: scoped, short-lived, harm-budgeted authority on every action, learned automatically, with deception and operation-level sensing around it.
4. **Front-page moment [Proposal]: "We published our bugs."** A live, public siege of an app whose vulnerabilities we disclose in advance. The world's AI agents and hackers attack it. Harm stays bounded and measured in public. It is gated on the authority experiment succeeding first.
5. **Out-of-the-box bet [Idea]: put the attacker on the expensive side.** In the AI era, generating something plausible is cheap and verifying it is expensive. The defender should generate and the attacker should have to verify (§5).

---

## 1. What the agent internet looks like in 2027

| Layer | 2027 picture | Basis |
|---|---|---|
| **People** | Delegate tasks (buy, book, file, code, operate SaaS) to personal and work agents | [Trend] consumer and enterprise agent adoption |
| **Agents** | Long-running and multi-step. Agent task length doubles about every 4.3 months (METR), so agents run **multi-day** tasks by late 2027 | [Trend] METR; [Bet] that it continues |
| **Agent protocols** | Tool access (MCP-class), agent-to-agent messaging (A2A-class), agent payments and signed agent identity become common plumbing | [Trend] protocol launches 2025–2026; [Bet] wide adoption |
| **Tools and APIs** | Every SaaS and internal system exposes tools for agents; many are thin wrappers over **legacy web apps** | [Bet] |
| **Legacy apps and data** | Still the same PHP / Rails / Java apps and databases underneath, still with known bugs; patching still takes ~43–55 days | [Trend] DBIR 2026, Edgescan 2026 |

**The key shift:** traffic is no longer "anonymous user vs app". It is **"agent, carrying someone's authority, calling a tool"**. Who may do what, on whose behalf, becomes the center of security.

## 2. What attacks look like in 2027

| # | Attack | How it works | Why 2027 |
|---|---|---|---|
| T1 | **Autonomous cyber operations** | Agent swarms run OSINT (photos, imagery, social) → target selection → social engineering → exploitation → lateral movement → harm | Cost per attempt falls ~5–50x/yr (our forecast). Campaigns at ~$25/target already reported. Mid-market becomes worth attacking at scale |
| T2 | **Borrowed authority (agent hijack)** | Injected content steers a legitimate agent into an allowed but harmful action: bulk export, payment, mass delete. No break-in needed | Agents hold real grants; classic authorization sees a valid request |
| T3 | **Tool and agent supply chain** | Malicious or compromised tool servers, poisoned tool descriptions, impersonated agents in agent-to-agent chains | Tool ecosystems grow faster than review |
| T4 | **Disclosure-speed exploitation** | A new CVE is weaponized in hours; legacy apps stay exposed for weeks | Mandiant TTE ≈ −7 days; 23% of KEVs exploited on or before publication |
| T5 | **Denial-of-wallet** | Attackers force the defender's own AI agents and pipelines to burn budget | AgentDoS: 36 resource-exhaustion vulns in 16 of 20 agents |

**What stops working:** defenses that depend on the attacker's cost or ignorance (rate limits, token tax, obscurity, moving target alone). A 10x cost defense is cancelled in ~7–17 months.

## 3. The architecture and defense mechanisms [Proposal]

**Principle (unchanged from `CLAUDE.md` §4):** AI decides and learns offline; a **deterministic kernel** enforces on the hot path.

```
            ┌───────────────────────────── OPERATION SENSING ─────────────────────────────┐
            │  correlates steps across surfaces and time · seeded deception (OSINT + app)  │
            └──────────────────────────────────────────────────────────────────────────────┘
 person ─► agent ─► [ AUTHORITY GATEWAY ] ─► tool / API ─► legacy app ─► [ DATA BROKER ] ─► data
                     │ scoped, short-lived, attenuable grant on every action
                     │ bound to: identity + delegation chain + intent + harm budget
                     │ verified by signature (or ZKP across org boundaries)
                     │ above the harm budget: step-up challenge to the person
                     ▲
            [ AUTHORITY LEARNER ]  learns who-owns-what / which action needs which grant
                                   from code + schema + legitimate traffic (offline)
            [ VERIFIED HARDENING ] regenerates legacy code to remove dangerous patterns,
                                   checked equivalent (the PoC verifier); rotation = detection
```

| Mechanism | What it does | Maps to |
|---|---|---|
| **Authority gateway** | Every action carries a scoped, short-lived grant; the gateway checks it and does not need the app's business logic | T1, T2, T4; experiment rev. 2 |
| **Harm budget per grant** | Limits on rate, size and value per grant (e.g., "export ≤ 50 rows/hour"). A hijacked or stolen grant causes **bounded** harm | T2, stolen grants |
| **Authority learner** (the moat) | Learns the authority binding automatically; measured for accuracy and poisoning resistance | Experiment rev. 2 |
| **Data broker** | Least-privilege data window outside the app; a live exploit reads only what the grant allows | PoC M-ISO (6 leaked credentials → 0) |
| **Delegation proofs** | Agent-to-agent and cross-org: prove "I hold a valid grant for this action" without revealing the policy (signed capabilities first; ZKP if it hides something that matters) | T3; D6 in `PROBLEM.md` |
| **Operation sensing + deception** | Correlates steps that look harmless alone; plants marked decoys in public and app surfaces so an operation reveals itself | T1; Ayzenshteyn et al. USENIX '25 |
| **Verified hardening** | Removes dangerous patterns in legacy code, verified equivalent; rotation and deception as detection add-ons | PoC `[Decided-ish]` product story |
| **Cheap, deterministic hot path** | No LLM call per request; fixed cost per check | T5; kill-risk D |
| **Authority challenges** (challenge-response) | The API challenges the caller to prove it is *allowed*, not that it spent effort or is human. Three forms: a per-request signature with the grant's key, a step-up to the human above the harm budget, and a zero-knowledge proof of a valid grant across organizations | T2, stolen grants; experiment +POP / +STEP-UP |

### Challenge-response: ask "are you allowed?", not "did you pay?" (suggested by infiBoy)

| The challenge asks the caller to prove that it... | Examples | In 2027 |
|---|---|---|
| spent effort | proof-of-work, puzzles (Kasada, Anubis) | **Erodes.** It is a cost defense: a 10x multiplier is cancelled in ~7–17 months, and it slows legitimate agents |
| is human | CAPTCHA, Turnstile | **Wrong question.** AI already solves them, and most legitimate traffic is agents |
| is allowed | proof of possession, step-up, zero-knowledge proof | **Holds.** It doesn't depend on the attacker's cost, and it extends the authority gateway |

How the third kind fits:
1. **Every request is signed with a key bound to the grant** (DPoP, RFC 9449; HTTP Message Signatures, RFC 9421; Web Bot Auth). A stolen token is useless without the key.
2. **Step-up for high-harm actions** (OAuth step-up, RFC 9470; OpenID CIBA). Above the harm budget, only the human behind the agent can answer, with a passkey or a phone approval. Content that hijacked the agent (T2) cannot produce that signature. This pairs with X3 (undo and a second signature).
3. **Zero-knowledge proofs are challenge-response protocols.** Schnorr identification is one, and Fiat-Shamir makes it non-interactive. Across organizations, the challenge is: "prove you hold a valid grant for this action, within the harm budget", without revealing identity or policy (Privacy Pass, anonymous credentials). This gives ZKP a clear role (D6 in `PROBLEM.md`).
4. **The challenge as a sensor.** Put bait inside the challenge. A well-behaved client reads only the expected fields and never acts on it. An LLM agent that reads the text tends to respond, so the challenge itself flags the attacker.

**Rule:** the challenge must demand something the attacker doesn't have: a key or a person. In the PoC (M3), tokens embedded in the page were re-mapped in about one request. Any challenge whose answer the client can read or compute will be solved by an agent.

**Costs to watch:**
- **Client adoption.** Standards help, and the gateway handles the challenge, so the app itself is unchanged.
- **Approval fatigue.** With too many step-ups, people approve without reading.
- **Denial-of-wallet.** Challenges must be stateless and cheap to verify.

These are tested in `experiment-authority-enforcement.md` (+POP and +STEP-UP, PR #16).

**What we claim:** bounded, measurable harm and early detection at the steps we control. **What we don't claim:** absolute protection, or control over OSINT and physical-world steps.

## 4. The front-page moment [Proposal]

### The event: "We published our bugs."

We run a realistic app (multi-tenant SaaS with payments) with **known, unpatched vulnerabilities**, and we **publish them**: source code, the vuln list, and our defense design. Then we invite everyone to attack it:
- the world's AI agents, including frontier labs' cyber agents;
- top human hackers;
- anyone with a laptop.

A live public scoreboard shows:
- attempts made (expected in the millions);
- attacker compute spent;
- harm achieved: rows leaked, money moved, admin taken. **The target is that this stays at zero or bounded.**

**Why it makes the front page:**
- **Counterintuitive.** Security has always relied on secrets; this defense works even when the attacker knows everything. That is the thesis, demonstrated.
- **Spectator-friendly and measurable.** A live counter, a bounty, a clear win or lose.
- **Timely.** It answers the 2027 headline fear (AI agents attacking at scale) with data, not claims.

### The capability we expose alongside it

- **Open-source authority gateway + harm budgets:** "put it in front of any app in an afternoon." It runs in the event itself, so anyone can reproduce the result.
- **A public report:** every attack run, every log, cost per successful compromise vs our defense cost. This becomes the reference dataset for AI cyber operations.
- **Optional companion:** a rebuild of a real, public incident chain (e.g., the HF July 2026 intrusion) in our lab, showing the same operation ends in bounded harm.

### Gates (it must not run before these pass)

| Gate | Pass criterion |
|---|---|
| G1 — Lab proof | Authority experiment rev. 2 meets its thresholds: learned binding, harm ≤ 10%, over-block ≤ 2% |
| G2 — Private siege | Invited red teams and a few frontier-lab agents attack for 2–4 weeks; harm stays bounded |
| G3 — Safety and legal | Fully isolated infrastructure, no real user data, clear rules of engagement, legal review, a bounty program |
| G4 — Kill switch | If a real break happens, we publish it honestly and fix it. The report is part of the event either way |

**Biggest risk:** a public break is very visible. A G2 failure must stop the event, and a public failure must be handled as a published finding, not hidden.

### Rough 2027 timeline [Bet]

| When | Milestone |
|---|---|
| Q4 2026 – Q1 2027 | G1: authority experiment rev. 2; 10+ buyer interviews; design partners |
| Q2 2027 | G2: private siege with invited red teams and labs; open-source gateway alpha |
| Q3 2027 | **Public siege** + open-source launch + live scoreboard |
| Q4 2027 | Public report: "AI cyber operations vs authority boundaries" |

## 5. Out-of-the-box directions [Idea]

> Brainstorm, 2026-11-04, for debate. None of these is validated. Each lists its main risk.

### The inversion that connects them: put the attacker on the expensive side

In the AI era, generating something plausible is nearly free, and checking whether it is true is expensive. This is Brandolini's law: refuting nonsense takes far more energy than producing it.

Today the attacker sits on the cheap side, generating endless attempts. The defender sits on the expensive side, checking, filtering and triaging alerts. **Swap the sides: the defender generates, and the attacker must verify.**

This extends Breakthrough #1 (make the attacker waste compute), but it erodes more slowly than the cost-based defenses in §2:
- Verifying what is real needs an outside source of truth, not just compute.
- The defender's generation also gets cheaper as prices fall.

### Mechanisms

**X1. Let them win, in a world we generated**
- **How:** on a high-confidence attacker signal, such as a bait hit, don't block. Blocking teaches the attacker what doesn't work. Instead, move the session to a generated copy with synthetic data, fake success and fake admin rights.
- **Why it's strong:** the attacker reports success and stops searching for the real path. Every "stolen" record carries a per-session watermark, so when it surfaces for sale it names the operation it came from.
- **Risk:** a false positive sends a real user to a fake world. Trigger only on very strong signals.

**X2. A whole parallel world, not one honeypot**
- **How:** research already shows LLM agents learning to spot single honeypots (cited in `competitors.md`, PR #15). A consistent fake world is much harder to spot without an outside source of truth: subdomains, DNS records, documents, staff in the internal directory and infrastructure that all match each other.
- **Why it's strong:** "knowing everything" becomes a weakness. The attacker has to take in everything, including the world we built. In the photo → location → satellite example, the operation's digital step lands on a twin of the company.
- **Risk:** legal and ethical. Use only our own and the customer's assets. No fake profiles on other people's platforms, and never mislead real customers, partners or journalists.

**X3. An undo button for the internet**
- **How:** harm is what cannot be reversed. High-harm actions above a threshold (money transfers, deletions, permission changes, mass sends) are made reversible. They enter a short hold, can be cancelled, or need a second signature from a human or a policy. This is timelock and multisig applied to agent actions.
- **Why it's strong:** a hijacked agent with a valid grant still cannot cause irreversible harm (T2). It is also a concrete answer to the "blockchain-like hardening" idea in `CLAUDE.md` §4.
- **Risk:** a data leak is irreversible by nature. For reads, harm budgets and watermarking remain the controls.

**X4. Herd immunity**
- **How:** today attackers benefit from monoculture (one exploit works on thousands of targets), while each defender learns alone. Flip it: every target is unique, and every attack attempt at one customer becomes a "vaccine" for the whole network within minutes, as a new test case, decoy or harm-budget rule.
- **Why it's strong:** attackers pay again for every target, and defenders pay once for the whole network. It turns "gets stronger when attacked" into a real mechanism.
- **Risk:** defenses must actually transfer between customers without sharing customer data.

### Strategic moves

**X5. Put authority inside the attacker's model (a consent registry)**
- **How:** most 2027 attackers will run on the strongest commercial models. Labs cannot tell an authorized pentester from a criminal, and today they ban accounts after the fact. Proposal: a signed, machine-readable scope file, an extension of `security.txt` (RFC 9116), that says what may be tested, what may not, and where the bug bounty program is.
  - A legitimate agent checks it before acting.
  - The model itself refuses to act against a target that did not consent.
  - The lab gets a monitoring signal.
- **Why it's strong:** attackers move to open-weights models, which are weaker, so the bar rises. Labs become allies and possibly customers, and we become infrastructure.
- **Risk:** who decides what counts as consent? It must not block legitimate security researchers. It has to be an open standard, not us as gatekeepers.

**X6. The buyer is the insurer**
- **How:** R16 (no buyer) is our top risk. Cyber insurers have urgent, budgeted pain: AI-involved breaches cost roughly $1M more (IBM 2026, `cost-baseline-literature.md` §3). Insurers already require controls such as MFA as a policy condition.
- **Why it's strong:** a harm budget per grant is exactly what an insurer wants, because a known maximum loss is a risk you can price. Insurers can require it or discount premiums for it, and one insurer decision can bring thousands of customers.
- **Risk:** long sales cycles and conservative buyers.

### Front page

**X7. Become the benchmark every lab cites**
- **How:** frontier model releases typically include cyber-capability evaluations. Labs lack a realistic, defended range that measures harm rather than CTF solves. If our siege (the app with published bugs plus the defense) becomes that benchmark, every launch says "the new model reached X% on the GENER.NET siege."
- **Why it's strong:** whoever owns the benchmark owns the narrative, as SWE-bench did for coding. It is a headline at every model launch, not a one-off event.
- **Risk:** it needs high research credibility: methodology, reproducibility and academic publication.

**X8. Two sharper events**
- **A vault with published bugs:** the §4 siege, plus a key to a wallet holding real money inside the app. Whoever extracts it keeps it. The risk is that a public loss is a real loss, so it is gated on G1–G3.
- **"One photo was enough":** with a company's consent, or on ourselves, show an AI agent going from one public photo to the location, the building, the staff and a path to harm in X hours for $Y. Then show our layer stopping the last step. This makes the operations thesis a story anyone understands. Never run it on a target that has not consented.

### A design principle for the 2027 internet

**"Browse without identity; act only with identity."** Anyone, person or agent, can browse public content anonymously. Every action that changes something, and every access to sensitive data, requires a signed identity, a grant and a harm budget. This sentence could become a standard and the opening line of the pitch.

### Picks (for debate)

- **Thesis:** X1 + X2, "the defender generates, the attacker verifies." A candidate for Breakthrough #3 if both founders agree.
- **Strategic move:** X5, because it flips the asymmetry at the model itself.
- **Path to the front page:** X7, because it repeats at every model launch.

In one sentence: in 2027 we decide what the attacker's AI sees and what it is allowed to do, and we measure it in public.

### Boundaries

No hack-back, no fake profiles on other people's platforms, and no public release of attack tools.

## 6. The full stack: four layers, one job each [Idea]

> Added 2026-11-04 after the lab results (PRs #23, #26, #28, #29). Layers only add strength when each stops something the others don't.

| Layer | Its one job | Status |
|---|---|---|
| **Learned authority model** (the core) | **Prevent harm:** who may touch which record, which fields, which one-shot actions. Learned from code and traffic, enforced in front of the unchanged app | Lab: blocks seeded flaws; learning from code resists poisoning. Being tested on an app we didn't write (VAmPI) |
| **Per-session interface** | **Sense:** how strong an agent is; tracer words that link sessions into one operation | E1 passed (usability). Sensing (E3, E4) not built |
| **Zero-knowledge proofs** | **Prove across organizations:** an agent from company A proves a valid grant to company B without revealing identity or policy | Not built. Adopt only if it hides something that matters; signed capabilities first |
| **Proof-of-work** | **Slow floods** on anonymous endpoints only (sign-up, public search). Never the main defense | Not built. It erodes as compute gets cheaper (cost forecast, PR #17) |

Only the first layer stops harm. The other three surround it with detection, cross-org proof and rate shaping.

### Ideas checked and set aside

- **Mining cryptocurrency (e.g. Bitcoin) with the attacker's proof-of-work.** Set aside, 2026-11-04.
  - **It was tried:** Coinhive mined in visitors' browsers, shut down in 2019, and "cryptojacking" is now blocked by browsers and antivirus.
  - **The revenue per request is negligible.** Legitimate agents pay the same cost.
  - **Attacker compute gets cheaper** every year, and dedicated mining hardware beats general CPUs by orders of magnitude.
  - **Regulatory and reputation risk** with security buyers.
  - A better revenue line is pricing by harm prevented, through insurers (X6).

## Open questions

1. Is the delegated-authority internet in §1 real for our first buyers in 2027, or still mostly web apps (R01/R14)?
2. Should the event's app be agent-facing (tools, MCP-class) or a classic web app? It is more newsworthy agent-facing, and easier to win as a classic web app.
3. Do we partner with a frontier lab for the event (credibility, their agents) or keep it independent?
4. Which buyer does the front-page moment pull in: AppSec, CISO/SOC, or the platforms that host agents?
5. X5: would a lab's safety team adopt a consent registry? Ask one before building anything.
6. X6: add two or three cyber insurers to the problem interviews alongside CISOs.
7. X1/X2: how strong must an attacker signal be before switching a session to a generated world, and how do we measure false positives?
8. Challenge-response: which client standards do legitimate agents already support (DPoP, HTTP Message Signatures, Web Bot Auth), and how many step-ups per day will users accept?
