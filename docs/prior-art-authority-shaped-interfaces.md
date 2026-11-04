# Prior-Art Check: Authority-Shaped Interfaces (R13)

> **Status:** [Idea] — research snapshot for founder review, not a decision. **Date:** 2026-11-04 · **Branch:** `research/prior-art-authority-shaped-interfaces`
> **Checks:** `docs/authority-shaped-interfaces.md` §7 (PR #21). **Risk:** R13 in `docs/STRATEGIC_RISK_REGISTER.md`. **Related:** `docs/competitors.md` (PR #15), `docs/experiment-authority-enforcement.md` rev. 2 (PR #16).
> **Method:** one day of web research on 2026-11-04. Not exhaustive, not a patent search, not legal advice.
> **Marks:** **(vendor)** = the company's own claim, or press coverage based on its announcement. **(unverified)** = taken from a secondary source or from a page I could not read in full. Everything else comes from a primary page (docs, paper page, spec, patent record), mostly through search summaries. The items that carry the verdict were opened directly: the MCP draft spec, Ote, AgenTRIM, HCP, the three patents, Harper, Permit.io, HoneyMCP and the Semgrep proposal.

## Verdict

1. **The mechanism is not new.** "You can only name what you are allowed to use" is the object-capability idea, which is decades old. Interfaces generated from a role's permissions already ship: Hasura, PostgREST and Directus build each role's schema or OpenAPI from its grants. For agents, MCP gateways already hide the tools an identity may not call, and the MCP draft spec now says the tool set "MAY vary by the authorization presented on the request". Opaque per-session handles instead of database IDs are OWASP's textbook fix for IDOR.
2. **The delivery is crowded.** An agent door (MCP) in front of an existing, unchanged API is a shipped feature at Microsoft (Azure API Management), AWS (AgentCore Gateway), Cloudflare, Kong and IBM (ContextForge). Funded startups (Permit.io, Oso, Kontext, Astrix, Keycard, Arcade) sell authorization and credential scoping for agents.
3. **Learning the grant (claim 2) is the least covered claim, but it is not empty.** Ote (OSDI '26) extracts database access policies from Rails code. Passe (2014) learned query constraints from tests. AWS, Oso (private beta), Traceable and F5 learn least privilege or object ownership from observed traffic. Progent, Conseca and AgenTRIM generate per-task tool policies for agents.
4. **Verified equivalence (claim 3): we found nobody doing it, but it is a weak moat here.** The interface compiler and translator are deterministic, so proving them correct is good engineering. It is not the hard problem it was for the PoC's LLM-written variants. The hard question is whether the learned grant is right.
5. **Spelling as a sensor (claim 4) is half old.** A Shape Security patent (priority 2013) treats "a call to a name we never served" as a bot signal. A CA Inc. patent (priority 2017) rotates API URLs agreed between client and gateway, and drops and logs invalid ones. Tracer words are the old canary-trap idea, and our own PoC M3 already showed reuse of a foreign map tripping a wire. **Not found anywhere:** measuring how strong an agent is from how it learns a never-seen interface.
6. **Everything reduces to claim 2.** Tool-level filtering is a commodity. Our shape goes further, to resource handles and fields, which gateways don't do because they don't know who owns what. Hasura and PostgREST get that knowledge from hand-written row rules. So the security value of the shape depends entirely on learning the ownership binding.
7. **What is left is a combination:** a learned grant, compiled into a per-session interface with handles, verified against the unchanged app, plus strength and tracer telemetry. We found no product or paper that does all of it. But a combination of known parts is a thin moat. Each incumbent already owns one part and can add the next.
8. **For R13 the risk is real and now concrete.** If we pitch "the interface is the permission", an informed buyer or investor will hear "an MCP gateway with tool filtering". The defensible part, if any, is the **learned and verified authority model for apps that never wrote one down**. That is exactly what the authority experiment (rev. 2) tests.

## 1. What was checked

The concept doc names four candidate differences:

| # | Claimed difference | In plain words |
|---|---|---|
| 1 | Interface generated from the grant | Each session's verbs, fields and resource handles come from what it is allowed to do. Disallowed things have no name |
| 2 | Grant learned automatically | Who owns what, which fields are privileged, which actions are one-shot: learned from code and traffic, not written by hand |
| 3 | Verified equivalent | The generated interface plus the translator behave exactly like the original app, limited to the grant |
| 4 | Spelling as a sensor | Unique per-session names show how strong the agent is, and link sessions run by one operator |

Plus the delivery: agent traffic, in front of unchanged legacy apps.

## 2. Summary table

**Yes** = already does this · **Partly** = a weaker or narrower version · **No** = not found

| Area | Examples | (1) From grant | (2) Learned | (3) Verified | (4) Sensor | What is left for us |
|---|---|---|---|---|---|---|
| Object capabilities | E, Capsicum, WASI, Cap'n Proto, capability URLs, web-keys | **Partly**: the principle, and handles | No | No | No | Retrofitting it onto an unchanged app from outside |
| Attenuated tokens | Macaroons, Biscuit, UCAN | Partly: they narrow the grant, not the interface | No | No | No | Nothing. Reuse one as our grant format |
| GraphQL and per-role schemas | Apollo safelists and contracts, WunderGraph, Hasura, PostgREST, Directus | **Yes, per role** | No: rules are hand-written | n/a: generated from the DB, nothing to translate | No | Per session (not per role); apps not built on a schema engine |
| API gateways | Apigee API products, Tyk policies | Partly: configured by hand per product or key | No | No | No | Generating instead of configuring |
| API security from traffic | F5 Policy Builder, Traceable, F5 Distributed Cloud, AWS IAM Access Analyzer | No | **Partly**: allowlists, ownership models, least-privilege IAM | No | No | Using learned app-level authority to enforce, not only to alert |
| MCP gateways and servers | agentgateway, Envoy AI Gateway, Cloudflare, Workato, Speakeasy, IBM ContextForge, Azure APIM, AWS AgentCore, Harper, MCP draft spec | **Yes, per identity, at tool level** | Partly: Permit's default per-tool policies (vendor) | No | No | Per-session handles and fields, a learned grant, verification |
| Agent-authorization startups | Capsule, Kontext, Geordie, OpenBox, Astrix, Permit.io, Oso, Keycard, Arcade | No: they allow, deny or approve calls, and scope credentials | Partly: Oso, from observed access (beta, vendor) | No | No | Shaping the interface itself |
| Polymorphism and MTD | Shape/F5, NOMAD, SQLrand, protocol dialects, CA and Dish patents, SSRN 2026, our M3 | No: random, not grant-shaped | No | Partly: SSRN checks that variants keep functionality | **Yes** for "unserved name" detection; tracer shown in our M3 | Grant shaping; strength measurement |
| Web-app authorization research | MACE, Passe, Blockaid, Ote, debloating, policy mining | No | **Yes, in research**: Ote from code, Passe from tests, mining from logs | Partly: Blockaid checks each query against a policy | No | Code plus traffic, at the agent door, under a white-box attacker |
| Agent least-privilege research | CaMeL, Progent, Conseca, AgenTRIM, HCP, Semgrep proposal, AWI | Partly: per-step tool filtering, capability tokens, handles | Partly: LLM-written per-task policies | No | No | The server-side version, in front of an app the defender owns |
| Agent detection and tracing | LLMmap, Palisade honeypot, HoneyMCP, traitor tracing, canary traps | No | No | No | Partly: model fingerprint, timing, decoy tools, per-copy tracers | **Strength from learning a fresh interface: not found** |

## 3. Area by area

### 3.1 Object capabilities and capability URLs

- **What exists.**
  - In object-capability systems a reference both names a thing and grants the right to use it. You cannot reach what you hold no reference to. Facets and membranes hand out narrowed views of an object (Miller's 2006 thesis on E).
  - Capsicum (USENIX Security 2010) puts a process in "capability mode": no global namespaces, only the descriptors delegated to it.
  - WASI gives a component no ambient authority. Each capability is a separate import that the host grants, and handles are unforgeable. The component model can interpose on an API to narrow it without changing the caller.
  - Cap'n Proto RPC: a reference both designates a remote object and grants the right to call it.
  - Capability URLs (W3C TAG) and web-keys (Close, 2008) put the permission inside an unguessable URL, including one-shot links such as password resets.
- **What it covers.** The core idea of claim 1, in principle. "Vocabulary is permission" is the object-capability slogan, and the concept doc already says so. It also covers opaque handles (A1) and one-use handles (A3).
- **What it doesn't.** These systems are built that way from the start. None retrofits capabilities onto an unchanged legacy app from outside, learns the grant, verifies equivalence, or senses the client.
- **Left for us.** The retrofit. That is an engineering contribution, not a new idea.

### 3.2 Macaroons, Biscuit, UCAN

- **What exists.** Tokens that the holder can narrow without asking the issuer: caveats in macaroons (NDSS 2014), Datalog checks in Biscuit, signed delegation chains in UCAN where each step can only keep or narrow rights.
- **What it covers.** How a grant is represented, narrowed and passed to a sub-agent.
- **What it doesn't.** The interface does not change. The server still exposes everything and checks the token.
- **Left for us.** Nothing to compete on. Use one as the grant format. Semgrep's 2026 proposal (3.10) is token-agnostic for the same reason.

### 3.3 GraphQL allow-lists and per-role schemas

- **What exists.**
  - Apollo persisted query lists: in safelisting mode the router rejects any operation not registered at build time.
  - Apollo contracts: filtered schema variants per audience, built from `@tag` directives. Each variant has its own docs and explorer.
  - WunderGraph: its Cosmo router runs only pre-registered "persisted operations" if configured to (vendor). Its older backend-for-frontend product compiled GraphQL operations into JSON-RPC endpoints and exposed no GraphQL endpoint (unverified: those docs are no longer reachable).
  - Hasura builds a separate GraphQL schema for each role from its permission rules (community answer and issue reports; the official docs cover per-role root-field visibility). A role cannot even name a column it may not read.
  - PostgREST: by default the OpenAPI output depends on the permissions of the role in the request's JWT.
  - Directus: the generated OpenAPI spec is based on the current user's read permissions (docs; one bug report shows non-admins getting access-denied).
- **What it covers.** Claim 1 per role. This is the strongest existing prior art for "an interface generated from the grant".
- **What it doesn't.**
  - Not per session: everyone with the same permissions sees the same interface.
  - No opaque handles: global IDs still exist, and hand-written row rules do the checking.
  - Only for apps built on these engines, not for an existing app.
  - Nothing is learned, and there is no sensor.
- **Left for us.** Per-session handles, and doing this for apps that were not built on a schema engine.

### 3.4 API gateways that filter per consumer

- **What exists.** Apigee API products restrict which methods reach which paths per product, with quotas per operation. Tyk keys and policies carry an `allowed_urls` list of path patterns and methods.
- **What it covers.** Claim 1, weakly. The filtering is set by an operator, static, per product or key. The consumer still sees the original API with parts hidden.
- **What it doesn't.** Per-session generation, learning, verification, sensing.
- **Left for us.** Generating instead of configuring. But this is the incumbents' home turf, and they could add it.

### 3.5 API security that learns from traffic

- **What exists.**
  - F5 Advanced WAF Policy Builder learns URLs, parameters and file types from traffic into an allowlist, and accepts suggestions automatically once enough traffic has been seen. The idea dates back to the 2000s (from memory) and still ships.
  - Traceable (Harness): its "security scheme" learns access patterns from authenticated traffic, for role- and scope-based authorization (vendor docs).
  - F5 Distributed Cloud: BOLA detection builds an identity-to-resource access model from traffic. The docs say it needs volume and several analysis cycles (vendor docs).
  - Salt says it baselines normal per-API usage to spot tampered IDs (vendor). We found no public detail of ownership learning.
  - AWS IAM Access Analyzer writes a least-privilege IAM policy from a role's CloudTrail activity.
  - Policy mining from logs (Xu and Stoller, 2014). Their key caveat applies to us: logs show only a lower bound of what a user is allowed to do.
- **What it covers.** Claim 2, for detection, allowlisting and cloud IAM.
- **What it doesn't.** These tools alert or block; they don't generate an interface. Access Analyzer learns AWS actions per role, not app-level ownership.
- **Left for us.** Learned app-level authority (ownership, privileged fields, one-shot actions) good enough to enforce, not only to alert. The lower-bound problem (rare legitimate flows) is known and unsolved in general. It is our C3 control.

### 3.6 MCP gateways and per-user tool filtering

- **What exists.**
  - **The MCP draft spec** (read on GitHub, 2026-11-04) says the tool set "MAY vary by the authorization presented on the request". It also says the set "MUST NOT vary per-connection" and that "MCP has no protocol-level session". Draft text may change.
  - agentgateway and Envoy AI Gateway: CEL rules on JWT claims decide which tools a client can see or call. Unauthorized tools are hidden, and calls are checked again.
  - Cloudflare MCP server portals: admins choose which tools each portal exposes, and users sign in through Cloudflare Access.
  - Workato limits tool groups to user groups. Speakeasy added per-server tool filtering with RBAC (vendor). Harper's own MCP server filters `tools/list` per session to what the user's role can invoke (vendor docs).
  - IBM ContextForge turns REST endpoints into MCP tools and composes "virtual MCP servers" from registered tools, with teams and RBAC. Azure API Management exposes a REST API it manages as an MCP server, with all or selected operations as tools and its policies applied. AWS AgentCore Gateway wraps REST, OpenAPI, Lambda or legacy HTTP services as MCP tools, with authentication and authorization at the gateway (vendor). Kong generates an MCP server from an API already behind it (vendor). Stainless and Speakeasy generate MCP servers from OpenAPI specs (vendor).
  - Permit.io MCP gateway: a proxy, deny by default. Tools are classified read, write or destructive. Admins set a trust ceiling per user, each call is bound to a human and an agent, and the upstream server is unchanged (vendor docs). Its launch post says it generates per-tool policies when a server is connected (vendor, unverified).
- **What it covers.** Claim 1 per identity, at the tool level, and the delivery: an agent door in front of an unchanged API. This is the most direct competition.
- **What we did not find.** Per-session opaque resource handles that replace IDs, per-session field vocabularies, re-handling of responses, learned grants (apart from Permit's per-tool defaults), verification, sensors.
- **Design note.** If our door speaks MCP, per-session spelling must be keyed to a per-session credential, not to the connection, to stay within the draft spec.
- **Left for us.** Handles, fields, a learned grant and verification. Tool filtering alone is a commodity.

### 3.7 AI-agent authorization startups

All rows are vendor claims or press coverage of announcements.

| Company | Stage (reported) | What it does | Overlap with claims 1–4 |
|---|---|---|---|
| Capsule Security (Israel) | $7M seed, Apr 2026 | Runtime "guardian agent" that watches agent actions in Cursor, Claude Code, Copilot Studio, ServiceNow and Agentforce | None; runtime monitoring and blocking |
| Kontext (Germany) | ~$4M seed, Sep 2026 | Sits between the agent and its tools. Checks each action against policy using the agent's identity, the resource and the assigned task | Task-aware policy (near 2). Allow/deny, not an interface |
| Geordie (UK) | $30M Series A, May 2026; won RSAC 2026 Innovation Sandbox | Agent discovery, governance and runtime remediation ("Beam") | None directly; posture and governance |
| OpenBox AI (US) | $5M seed, Mar 2026 | Runtime enforcement of identity, authorization, policy and risk; audit trails, cryptographic proofs, human-in-the-loop | None directly |
| Astrix Security (Israel) | Cisco announced intent to acquire, May 2026 (unverified terms) | Agent Control Plane: just-in-time, short-lived, narrowly scoped credentials from pre-approved permission profiles | Grant scoping (weak 1) |
| Permit.io | n/a | MCP gateway (3.6): Zanzibar-style authorization, consent, delegation chain | 1 per user per tool; 2 via default per-tool policies |
| Oso | n/a | "Oso for Agents": intent-aware permission modeling, pre-deployment simulations, enforcement at the action boundary. "Automated least privilege" from observed access patterns, private beta (unverified) | **Closest commercial overlap with 2** |
| Keycard | $38M total (unverified split) | Short-lived, task-scoped tokens; delegation chains | Grant scoping |
| Arcade.dev | n/a | Per-user, just-in-time tool authorization at execution time | Per-user tool auth |

- **What it covers.** Per-call decisions, scoped credentials, governance. That matches `competitors.md`: these firms mostly secure the organization's own agents.
- **What it doesn't.** None of them, as far as we found, reshapes the interface. Oso is closest on claim 2, Permit on claim 1.
- **Left for us.** The interface itself, and the hostile-agent case.

### 3.8 Interface polymorphism and moving-target defense

- **What exists.**
  - Shape Security (part of F5 since January 2020): per-request polymorphic web code against bots. Patent US10536479B2 (priority 2013, active to about 2034): an element is renamed consistently per request, and a client that uses the original name signals automation. This is our "ghost verb" signal, for browsers.
  - CA Inc. US10581800B2 (priority 2017, active to about 2038): client and gateway agree on a rotating URL key. The gateway checks the key and translates to the real address through a lookup table. Invalid keys are dropped, which makes probing easier to isolate and log. Time-based, not grant-shaped.
  - Dish US11829812B2 (priority 2021): an "obfuscator API" with the root API's structure but another industry's words, mapped to the same backend, to hide intellectual property. Not per session.
  - NOMAD (CNS 2013) randomizes HTML form-field names per page to stop bots. It blocked all five bots in its tests.
  - SQLrand (2004) randomizes SQL keywords and de-randomizes them in a proxy, so injected SQL fails. Polyverse's Polyscripting applies the same idea to PHP (`CLAUDE.md` §2).
  - Protocol dialects: MPD (2021) switches the dialect per handshake for MQTT and FTP. A 2025 formal treatment by Meadows, Meseguer and colleagues frames dialects as a lightweight first line of defense, not a replacement for authentication.
  - Generative MTD (SSRN, Oct 2026) produced 60 working variants of two apps, and the ASU work (2015–2017) translated a PHP backend. Agents that understand the app still succeed (`CLAUDE.md` §2).
  - Our M3: per-session route maps; reuse of a foreign map trips a wire; re-mapping takes about one request.
- **What it covers.** The detection half of claim 4, and part of claim 3 (checking that variants keep the app's behavior).
- **What it doesn't.** Grant shaping, strength measurement.
- **Left for us.** The shape is what separates the concept from MTD. But the shape is covered by 3.1–3.6, not by MTD.

### 3.9 Research on inferring and enforcing web-app authorization

- **What exists.**
  - MACE (CCS 2014) infers each request's authorization context by program analysis. It found privilege-escalation bugs in 5 of 7 apps.
  - Passe (IEEE S&P 2014) learns constraints between database queries from end-to-end tests, then enforces them. It ran 11 unmodified Django apps.
  - Blockaid (OSDI 2022) is a proxy between an unmodified app and its database. The policy is written as SQL views, and every query is checked for compliance and blocked if it fails.
  - **Ote (OSDI 2026)** extracts the access-control policy a Rails app enforces implicitly, by concolic execution of its code. On three real apps, the extracted policies exposed errors in the hand-written ones.
  - Debloating (USENIX Security 2019): removing server-side PHP code unused in observed usage roughly halved four apps and removed code tied to many past CVEs.
- **What it covers.** Claim 2 in research form: from code (MACE, Ote), tests (Passe) and logs (3.5). It also covers enforcement outside the app's own code (Blockaid's database proxy, Passe's sandboxed components), which mirrors our M-ISO data broker.
- **What it doesn't.** Agent-facing interfaces, sensors.
- **Left for us.** Combining code and traffic, staying accurate when a white-box attacker poisons the learning, and turning the learned policy into the agent's interface. Ote is the closest prior art for claim 2. Its authors (UC Berkeley, NYU) are natural expert contacts.

### 3.10 Research on least privilege for agents

- **What exists.**
  - CaMeL (2025) attaches capabilities to data and takes control flow only from the trusted request. It solves 77% of AgentDojo tasks with provable security, against 84% with no defense.
  - Progent (2025): a policy language for tool-call privileges. The paper reports that LLMs can write the policies.
  - Conseca (HotOS 2025): an LLM writes a just-in-time policy per task, and a deterministic checker enforces it.
  - **AgenTRIM (EMNLP 2026 Findings):** offline, it reconstructs and verifies an agent's tool interface from code and execution traces. At runtime it allows only the tools each step needs.
  - HCP (arXiv, June 2026): a reference runtime where grants, capabilities, handles and audit are explicit objects. It blocks all 10 modeled attacks in the author's own benchmark.
  - Semgrep (January 2026) proposed capability negotiation for agent protocols: advertised grants, scoped requests, opaque capability tokens, calls bound to a capability, and narrowing for sub-agents, scoped per task.
  - Agentic Web Interfaces (McGill and Mila, 2025) argue for interfaces designed for agents, not for people.
- **What it covers.** Claims 1 and 2 from the agent's side: limiting what an agent's own tools can do, per task, often with LLM-written policies.
- **What it doesn't.** These mostly protect an honest agent from prompt injection. They don't put a server-side door in front of an app the defender owns, face a hostile agent, verify against the app, or sense the client.
- **Left for us.** The server-side mirror. But AgenTRIM ("reconstruct the tool interface from code and traces, then filter per step") is uncomfortably close in spirit.

### 3.11 Measuring and tracing agents

- **What exists.**
  - LLMmap (USENIX Security 2025): about 8 crafted queries identify which of 42 LLM versions is behind an app, with over 95% accuracy.
  - Palisade's LLM Agent Honeypot (2024): prompt injection plus response timing to flag AI agents among 800,000+ attempts. MIT Technology Review reported 8 potential agents, 2 confirmed.
  - HoneyMCP (open source): adds decoy "ghost tools" to an MCP server, treats any call as an attack signal, and logs each session's call sequence.
  - Traitor tracing (Chor, Fiat and Naor, CRYPTO '94) and canary traps: each recipient gets a unique variant, so a leak names its source.
  - Synthetic tool worlds for evaluating agents exist (SynthTools, 2025, about 6,000 tools). RoTBench (2024) shows tool-use accuracy drops when tools and their parameters are perturbed with noise, which is a warning for E1.
- **What it covers.** Part of claim 4: fingerprinting the model, telling agents from humans, catching probes, tracing leaks.
- **What we did not find.** Inferring an agent's capability from how it learns a freshly generated interface, used as a live security sensor or index.
- **Left for us.** That idea, plus the specific tracer design. One limit: a careful operator who re-reads each session's description and keeps no memory across sessions leaves no tracer words. Tracers only catch operators whose sessions share state, for example sub-agents with shared memory.

## 4. What is genuinely new and what is not

### Not new — stop presenting these as ours

- **The principle.** "The interface is the permission" is object-capability security. The concept doc cites it, but it is the whole idea, not a footnote.
- **Generating the interface from the grant, per role.** Hasura, PostgREST, Directus, Apollo contracts.
- **Showing each agent only the tools its identity may call.** agentgateway, Envoy AI Gateway, Cloudflare, Workato, Speakeasy, Harper. The MCP draft spec explicitly allows it.
- **An agent door in front of an unchanged API.** Azure API Management, AWS AgentCore Gateway, IBM ContextForge, Kong.
- **Each of the A1–A5 constructions on its own:**
  - A1: per-session indirect object references (OWASP Top 10, 2010 and 2013).
  - A2: field allowlists against mass assignment (OWASP).
  - A3: one-shot capability URLs.
  - A5: separate tokens at the edge (the "phantom token" pattern).
- **"A call to a name we never served means automation or inside knowledge."** Shape patent (priority 2013), NOMAD (2013), CA patent (2017), our own M3.
- **Learning least privilege from observed use.** AWS IAM Access Analyzer, F5 Policy Builder, Traceable, Oso (beta).

### Narrow and unproven, but possibly defensible

- **Learned app-level authority for unchanged legacy apps (claim 2).** Ote does this from code, for Rails apps, at the database layer, as research. Traffic tools learn ownership for detection. Nobody we found learns ownership, privileged fields and one-shot actions from both code and traffic, and enforces them at an agent door. This is what the authority experiment rev. 2 tests (LEARN-T and LEARN-C against ORACLE). **If it fails, little of the concept is ours.**
- **Per-session handles and re-handled responses in front of an existing app.** No gateway we found ships this. But it is a feature: easy to copy once demand shows, and OWASP described the pattern long ago.
- **Verifying the interface plus translator against the original app (claim 3).** Not found. Useful as a trust argument for buyers ("we can show the door changes nothing else"). Weak as a moat, because the translator is deterministic.

### Nothing found — but also the least evidence

- **Agent strength from how it learns a fresh interface (E3), and a live capability index.** The closest are LLMmap and Palisade's timing. This depends on E1 (legibility) and E3.
- **Tracer words that link sessions into one operation (E4).** The concept (the canary trap) is old. Its use on agent operations is untested, and it has the limit noted in 3.11.

### What this means (proposals for discussion, not decisions)

1. **R13 stays High, now with concrete evidence.** After review, the register's evidence column could read: "MCP gateways and per-role schemas cover the shape; the open part is the learned grant."
2. **Reframe the differentiator.** Don't lead with "every agent gets its own language". Lead with: "We learn the authority model your legacy app never wrote down, enforce it at the agent door, and show the door changes nothing else." The shape is table stakes.
3. **Read E1's fallback honestly.** If E1 fails, "keep the shape on a stable protocol" is close to what MCP gateways and Hasura already do. Our only remaining difference would be the learned grant, plus verification.
4. **Prioritize the authority experiment (PR #16) over E3 and E4.** Claim 2 carries the moat; the sensor is a later bet.
5. **Test a segment hypothesis in interviews.** Almost every gateway product starts from an existing API or OpenAPI spec. A legacy web app with only HTML forms has no such contract, so its actions and authority must be learned. This may be where incumbents are absent. It is unverified.
6. **Watch list.** Oso's automated least privilege leaving beta. Permit's generated per-tool policies. Any MCP gateway adding per-session resource handles. AWS or Microsoft adding learned policies to their gateways.
7. **IP.** Before any provisional filing on per-session spelling, a patent attorney should review at least US10536479B2 (Shape), US10581800B2 (CA) and US11829812B2 (Dish). They are only the closest hits from a quick search, and their "active" status comes from Google Patents, which is not a legal conclusion. This is not legal advice.

## 5. Cheap next checks

- Read Ote (OSDI '26) in full, and ask its authors for a 30-minute call. Extraction and checking are our two hard parts.
- Read AgenTRIM in full: how does it "verify" a reconstructed tool interface?
- Ask Permit.io and Oso for demos. Do they ever reshape the interface, or only allow and deny? How are the per-tool and least-privilege policies produced?
- In buyer interviews, ask: "Do you already run an MCP gateway with tool filtering? What does it not solve for you?"
- Get a proper patent search from an attorney if E1 and E2 pass.

## Sources

Links have tracking parameters removed. Marks as defined at the top.

**Object capabilities and capability URLs**
- Miller, "Robust Composition" (PhD thesis, 2006): http://www.erights.org/talks/thesis/
- Object-capability model, membranes and attenuation (overview): https://en.wikipedia.org/wiki/Object-capability_model
- Watson et al., "Capsicum: Practical Capabilities for UNIX", USENIX Security 2010: https://www.usenix.org/conference/usenixsecurity10/capsicum-practical-capabilities-unix
- WASI security model: https://wasi.dev/security · repository and design principles: https://github.com/WebAssembly/WASI
- Cap'n Proto RPC protocol schema: https://github.com/capnproto/capnproto/blob/master/c++/src/capnp/rpc.capnp
- W3C TAG, "Good Practices for Capability URLs": https://www.w3.org/2001/tag/doc/capability-urls/
- Close, "Web-key: Mashing with Permission", W2SP 2008: https://www.ieee-security.org/TC/W2SP/2008/papers/s4p2.pdf
- OWASP Top 10 2010-A4 (per-user or per-session indirect object references): https://wiki.owasp.org/index.php/Top_10_2010-A4 · 2013-A4: https://wiki.owasp.org/index.php/Top_10_2013-A4
- OWASP Mass Assignment Cheat Sheet (not re-read in this pass): https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html
- Curity, phantom token pattern (vendor): https://curity.io/resources/learn/introspect-with-phantom-token/

**Attenuated tokens**
- Birgisson et al., "Macaroons", NDSS 2014: https://www.ndss-symposium.org/wp-content/uploads/2017/09/04_3_1.pdf
- Eclipse Biscuit: https://github.com/eclipse-biscuit/biscuit-rust
- UCAN specification: https://github.com/ucan-wg/spec

**GraphQL and per-role schemas**
- Apollo, persisted queries and safelisting: https://www.apollographql.com/docs/graphos/platform/security/persisted-queries
- Apollo, contracts: https://www.apollographql.com/docs/graphos/contracts/
- WunderGraph, "GraphQL is not meant to be exposed over the internet" (2020, updated 2026; vendor): https://wundergraph.com/blog/graphql_is_not_meant_to_be_exposed_over_the_internet
- Hasura, root field visibility per role: https://hasura.io/docs/latest/auth/authorization/disabling-root-fields/ · per-role introspection (community answer): https://stackoverflow.com/questions/68638483
- PostgREST, OpenAPI output and `openapi-mode`: https://docs.postgrest.org/en/v12/references/api/openapi.html
- Directus, specifications service (source): https://github.com/directus/directus/blob/bb86de93f05ae023d672cdef32316e8f413e1f49/api/src/services/specifications.ts · access-denied bug report: https://github.com/directus/directus/issues/6084

**API gateways**
- Apigee, managing API products and operations: https://docs.cloud.google.com/apigee/docs/api-platform/publish/create-api-products
- Tyk, securing APIs by method and path: https://tyk.io/docs/security/security-policies/secure-apis-method-path

**API security from traffic, and least privilege from use**
- F5, WAF Policy Builder: https://clouddocs.f5.com/bigip-next/latest/waf_management/waf_policy_builder.html
- Traceable (Harness), security scheme (vendor): https://docs.traceable.ai/docs/security-scheme
- F5 Distributed Cloud, runtime API security detections (vendor): https://docs.cloud.f5.com/docs-v2/web-app-and-api-protection/concepts/owasp-api-security
- Salt Security, OWASP API Top 10 whitepaper (vendor): https://content.salt.security/rs/352-UXR-417/images/SaltSecurity-Whitepaper-OWASP_API_Security_Top_10_Explained.pdf
- AWS, IAM Access Analyzer policy generation: https://aws.amazon.com/blogs/security/iam-access-analyzer-makes-it-easier-to-implement-least-privilege-permissions-by-generating-iam-policies-based-on-access-activity/
- Xu and Stoller, "Mining Attribute-Based Access Control Policies from Logs", DBSec 2014: https://arxiv.org/abs/1403.5715

**MCP gateways and tool filtering**
- MCP draft specification, server tools (read 2026-11-04): https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/draft/server/tools.mdx
- agentgateway, MCP tool access: https://agentgateway.dev/docs/kubernetes/latest/mcp/tool-access/
- Envoy AI Gateway, MCP (details unverified): https://aigateway.envoyproxy.io/docs/capabilities/mcp/
- Cloudflare, MCP server portals: https://developers.cloudflare.com/changelog/2025-08-26-mcp-server-portals/
- Workato, MCP gateway: https://docs.workato.com/en/mcp/mcp-gateway.html
- Speakeasy, MCP server tool filtering (vendor): https://www.speakeasy.com/changelog/post/2026-06-03-mcp-server-tool-filtering-a-self-service-device-agent
- Harper, MCP tools and resources (vendor docs): https://docs.harperdb.io/reference/v5/mcp/tools-and-resources
- IBM ContextForge MCP Gateway: https://github.com/ibm/mcp-context-forge
- Microsoft, expose a REST API in API Management as an MCP server: https://learn.microsoft.com/azure/api-management/export-rest-mcp-server
- AWS, AgentCore Gateway with MCP (vendor): https://aws.amazon.com/blogs/machine-learning/build-a-multi-account-ai-agent-with-agentcore-gateway-and-mcp/
- Kong, MCP gateway security (vendor): https://dev.to/konghq/mcp-gateway-security-why-your-ai-agents-need-a-gateway-58hn
- Permit.io MCP Gateway (vendor docs): https://docs.permit.io/permit-mcp-gateway/
- Stainless, MCP server from OpenAPI (vendor): https://www.stainless.com/docs/mcp

**AI-agent authorization startups (all vendor or press)**
- Capsule Security: https://www.securityweek.com/capsule-security-emerges-from-stealth-with-7-million-in-funding/ · https://helpnetsecurity.com/2026/04/15/capsule-security-platform/
- Kontext: https://siliconangle.com/2026/09/24/kontext-raises-4m-to-control-what-ai-agents-are-allowed-to-do-inside-businesses/
- Geordie: https://www.securityweek.com/geordie-raises-30-million-for-ai-security-and-governance-platform/ · https://tech.eu/2026/05/29/geordie-raises-30m-to-bring-security-and-governance-to-agentic-ai/
- OpenBox AI: https://pulse2.com/openbox-ai-5-million-raised-for-enterprise-ai-trust-platform-launch/
- Astrix Agent Control Plane: https://www.helpnetsecurity.com/2025/09/17/astrix-security-ai-agent-control-plane-acp/ · Cisco intent to acquire (secondary, unverified): https://convergedigest.com/cisco-to-acquire-astrix-security-to-address-ai-agent-identity-risks/
- Oso for Agents: https://www.osohq.com/docs/oso-for-agents/overview · automated least privilege (unverified): https://www.osohq.com/docs/get-started/automated-least-privilege · "Securing Agents Without Defeating Their Purpose": https://www.osohq.com/post/securing-agents-without-defeating-their-purpose
- Keycard (secondary, unverified): https://sacra.com/c/keycard
- Arcade.dev, authorization: https://www.arcade.dev/get-started/authorization/

**Polymorphism and moving-target defense**
- F5 completes acquisition of Shape Security (2020): https://www.f5.com/company/news/press-releases/f5-completes-acquisition-of-shape-security
- US10536479B2, "Code modification for automation detection" (Shape): https://patents.google.com/patent/US10536479B2/en
- US10581800B2, "Protecting computer servers from API attacks using coordinated varying of URL addresses in API requests" (CA Inc.): https://patents.google.com/patent/US10581800
- US11829812B2, "Application programming interface obfuscation systems and methods" (Dish Wireless): https://patents.google.com/patent/US11829812
- Vikram, Yang and Gu, "NOMAD", IEEE CNS 2013: https://people.engr.tamu.edu/guofei/paper/NOMAD_CNS13.pdf
- Boyd and Keromytis, "SQLrand", ACNS 2004: https://www.cs.columbia.edu/~angelos/Papers/sqlrand.pdf
- Mei et al., "MPD: Moving Target Defense through Communication Protocol Dialects": https://arxiv.org/abs/2110.03798
- "Protocol Dialects as Formal Patterns" (2025): https://arxiv.org/abs/2504.20637
- "Service-Preserving Generative Moving Target Defense for Web Applications" (SSRN, Oct 2026): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7611201

**Web-app authorization research**
- Monshizadeh, Naldurg and Venkatakrishnan, "MACE", CCS 2014: https://research.ibm.com/publications/mace-detecting-privilege-escalation-vulnerabilities-in-web-applications
- Blankstein and Freedman, "Automating Isolation and Least Privilege in Web Services" (Passe), IEEE S&P 2014: https://www.cs.princeton.edu/~mfreed/docs/passe-sp14.pdf
- Zhang et al., "Blockaid", OSDI 2022: https://www.usenix.org/conference/osdi22/presentation/zhang
- Zhang et al., "Extracting Database Access-Control Policies from Web Applications" (Ote), OSDI 2026: https://www.usenix.org/conference/osdi26/presentation/zhang-wen · arXiv: https://arxiv.org/abs/2411.11380
- Azad, Laperdrix and Nikiforakis, "Less is More: Quantifying the Security Benefits of Debloating Web Applications", USENIX Security 2019: https://www.usenix.org/conference/usenixsecurity19/presentation/azad

**Agent least-privilege research**
- Debenedetti et al., "Defeating Prompt Injections by Design" (CaMeL): https://arxiv.org/abs/2503.18813
- Shi et al., "Progent": https://arxiv.org/abs/2504.11703
- Tsai and Bagdasarian, "Contextual Agent Security: A Policy for Every Purpose" (Conseca), HotOS 2025: https://arxiv.org/abs/2501.17070
- Betser et al., "AgenTRIM: Tool Risk Mitigation for Agentic AI": https://arxiv.org/abs/2601.12449
- Liu, "From Tool Connection to Execution Control" (HCP): https://arxiv.org/abs/2606.29073
- Semgrep, "Security Like It's 1977: Capabilities for the Modern Agentic Web" (vendor blog): https://semgrep.dev/blog/2026/security-like-its-1977-capabilities-for-the-modern-agentic-web
- Lù et al., "Build the web for agents, not agents for the web": https://arxiv.org/abs/2506.10953

**Agent detection and tracing**
- Pasquini, Kornaropoulos and Ateniese, "LLMmap", USENIX Security 2025: https://www.usenix.org/conference/usenixsecurity25/presentation/pasquini
- Palisade Research, "LLM Agent Honeypot": https://arxiv.org/abs/2410.13919 · MIT Technology Review coverage: https://www.technologyreview.com/2025/04/04/1114228/cyberattacks-by-ai-agents-are-coming/
- HoneyMCP: https://github.com/barvhaim/HoneyMCP
- Traitor tracing (overview; Chor, Fiat and Naor, CRYPTO '94): https://en.wikipedia.org/wiki/Traitor_tracing
- SynthTools: https://arxiv.org/abs/2511.09572
- Ye et al., "RoTBench", EMNLP 2024: https://arxiv.org/abs/2401.08326
