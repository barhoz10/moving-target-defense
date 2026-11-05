# Positioning: Identity vs Object-Level Authorization

> Status: proposal for founder review. Nothing here is [Decided].
> Answers the recurring question: *"API keys and auth are already mapped to actions, so isn't this just an identity problem?"*
> Marks: **(vendor)** = the company's own claim or press based on it. **(unverified)** = secondary source or a page I could not read in full. Research date: 2026-11-04.
> Related: `docs/prior-art-authority-shaped-interfaces.md` (PR #25), learner results `projects/authority-lab/results/learn_t.md` (PR #26).

## Short answer

No. It is three problems stacked on top of each other, and identity is only the bottom one.

1. **Identity** says *who* is calling.
2. **Action-level authorization** says *which operation* that caller's role may call.
3. **Object-, field- and state-level authorization** says *which record*, *which fields* and *how many times*.

Layers 1 and 2 are crowded and mostly solved. Our seeded flaws all live in layer 3, and they all pass layers 1 and 2 cleanly. Layer 3 has good engines too, but every one of them assumes someone already wrote the rules down. In legacy apps nobody did. That is the gap we claim, and it is narrow.

## 1. The three layers, with our lab app

The lab app is a support desk with two tenants, Acme and Globex. Each tenant has agents and admins. Resources: tickets, comments, refunds, user profiles.

### Layer 1: Identity (who you are)

- **Tools:** API keys, SSO (SAML, OIDC), IAM, workload and agent identities.
- **Lab example:** Dana, an Acme support agent, logs in with a valid session. The app knows "this is Dana, tenant Acme, role agent".
- **What it answers:** is this caller real, and who are they?
- **What it does not answer:** anything about what Dana may touch.

### Layer 2: Action-level authorization (which operation your role may call)

- **Tools:** RBAC, OAuth scopes, API gateway route rules, MCP tool filtering.
- **Lab example:** the role `agent` may call `GET /api/tickets/{id}`, `PATCH /api/me`, `POST /api/tickets/{id}/refund`. The role mapping is correct.
- **What it answers:** may an agent call "read ticket" at all?
- **What it does not answer:** *which* ticket, with *which* fields, *how many* times.

### Layer 3: Object-, field- and state-level authorization

This is where the facts live in the app's data, not in the token.

| Flaw | What Dana does | Layer 1 | Layer 2 | Why it is harmful | OWASP |
|---|---|---|---|---|---|
| **A1 cross-tenant read** | `GET /api/tickets/13`, and ticket 13 belongs to Globex | valid key | agents may read tickets | the ticket belongs to another tenant | API1:2023 BOLA; IDOR; Top 10 A01 Broken Access Control |
| **A2 role in a profile update** | `PATCH /api/me` with `{"name": "...", "role": "admin"}` | valid key | agents may update their own profile | `role` is a field she must never set | API3:2023 Broken Object Property Level Authorization (mass assignment) |
| **A3 double refund** | `POST /api/tickets/7/refund` twice, or 8 times in parallel | valid key | agents may refund | a ticket may be refunded once | closest: API6:2023 Unrestricted Access to Sensitive Business Flows; a state or business-logic rule, not classic access control |

All three requests carry a valid API key and a correct role-to-endpoint mapping. No identity product, and no scope list, can stop them, because the answer depends on rows in the app's database: who owns ticket 13, which fields a role may write, whether ticket 7 was already refunded.

OWASP has ranked Broken Access Control first in its Top 10 since 2021, and BOLA is first in the API Security Top 10 (2023). This is the most common serious web flaw, not a niche.

**One sentence for the room:** *identity tells you it is Dana; only the app's data knows ticket 13 isn't hers.*

## 1b. Why now: the old world did not solve this either

The question behind the question: *if this flaw is old, didn't the pre-agent world already solve it?* No. It lived with it.

**How the old world handled it, and why that is partial:**
- **Pentests and bug bounties.** They find flaws one at a time, and each fix is a patch to one endpoint. Nothing ever writes the rule down in one place.
- **Rewriting onto an authorization engine** (OPA, Cedar, OpenFGA). This works, but it is expensive, so teams do it for new apps and almost never for legacy ones.
- **Automated scanners.** They rarely find these flaws. A scanner doesn't know that ticket 13 "isn't Dana's"; that takes understanding the app.

What actually protected legacy apps was that **these flaws were costly to find**, since a skilled human had to look.

**What changes with AI agents:**
1. **Finding the flaw gets cheap.** A reasoning agent tries another ticket id, adds a `role` field, sends the refund twice. That is what a human pentester did, now automated and at scale. Evidence: in our lab the semantic agent found and exploited the seeded flaws (`CLAUDE.md` section 9), and the Hugging Face intrusion ran about 17,600 agent actions.
2. **The UI stops being a guard.** Many legacy apps rely, without saying so, on the UI hiding a button or a field. Agents call the API directly, so that silent protection disappears.
3. **Your own agents become a risk.** Companies connect agents to legacy apps with an employee's credentials. A misled agent (for example through prompt injection) acts with a valid identity and a valid role, and still touches the wrong record. That is exactly layer 3, where identity does not help.
4. **AI may also make the fix affordable.** Writing the rules for an undocumented legacy app by hand was never worth paying for. Learning them automatically from traffic and code may be. That is what our learner tests.

**Shown vs assumed:**
- **Shown:** the problem is old and unsolved. In our lab and in the Hugging Face case, agents made finding and exploiting it cheap.
- **Assumed:** buyers feel it is urgent *now* and will pay for it. "An old problem everyone lives with" is usually hard to sell. The interviews in section 5 must test this.

**Line for the room:** *these flaws were always there, but they were expensive to find. AI agents make them cheap to find, for attackers and for your own well-meaning agents.*

## 2. Who covers which layer

| Category | Examples | Layer 1 | Layer 2 | Layer 3 | Where it stops |
|---|---|---|---|---|---|
| Identity vendors | Okta, Microsoft Entra, CyberArk | **Yes** | Yes, coarse (scopes, app roles, gateways) | Only through a separate engine (Okta) or a design proposal (Microsoft) | Need the rules handed to them |
| Agent-identity / agent-control startups | Astrix, Geordie, Kontext, Capsule | Yes (agent discovery, credentials) | Yes (per-tool, per-action) | Partly (Kontext: per resource and task, vendor) | Policy is written by humans; they see tools, not the app's data model |
| Authorization engines | OPA, Cedar / Amazon Verified Permissions, OpenFGA / Auth0 FGA, Permit.io, Oso | No (consume identity) | Yes | **Yes, fully capable** | You must write the model and wire the app to call it |
| MCP gateways | AWS AgentCore Gateway, Azure APIM, Cloudflare, Kong, IBM ContextForge, agentgateway | Yes | **Yes, per tool** | Weak (AgentCore Policy can check tool parameters) | Know tool names and arguments, not who owns record 13 |
| API security from traffic | F5 Distributed Cloud, Traceable, Salt | consume | learn routes and roles | **Learn identity-to-resource for BOLA detection** (vendor) | Detect and alert; we found no public evidence of enforcing a learned model by default |

### Identity vendors

- **Okta.** Core Okta and Auth0 are layer 1 and 2. Okta also sells **Auth0 FGA**, built on OpenFGA, a Zanzibar-style relationship engine that fully covers layer 3, and markets it for agents: "an agent can reach only the documents authorized for the session" (vendor). This is the identity vendor closest to us. **It stops where the model starts:** the customer writes the relationship model and makes the app write tuples and call `check`. For a legacy app that means a rewrite.
- **Microsoft Entra Agent ID.** Gives agents their own identities with app roles, delegated and app permissions, plus inheritable blueprint permissions. Scoping goes as fine as "this mailbox" or "this team" for Microsoft's own resources (Exchange RBAC, Teams RSC). For third-party apps it stops at scopes. A Microsoft security blog post (April 2026) proposes an "Authorization Fabric" for runtime RBAC/ABAC checks "beyond identity" (design proposal, unverified in full). **Signal: Microsoft openly says identity alone is not enough, and is moving toward layer 3.** It still assumes the policies are written.
- **CyberArk Secure AI Agents** (GA announced Nov 2025, vendor). Discovery, an AI agent gateway, zero standing privileges, audit of which agent acted for which human. Layer 1 and 2: it limits *credentials and privileges*, not which ticket.

### Agent-identity and agent-control startups

From PR #25, summarized (all vendor or press):

- **Astrix** (Cisco announced intent to acquire, unverified terms): just-in-time, short-lived, narrowly scoped credentials. Layer 1 and 2.
- **Geordie** ($30M Series A, 2026): agent discovery, posture, governance, runtime remediation. Layer 1 and 2.
- **Capsule** ($7M seed, 2026): a runtime "guardian agent" that watches agent actions. Behavioral monitoring, not a data-aware rule set.
- **Kontext** (~$4M seed, 2026): checks each agent action against policy using agent identity, resource and task. **Reaches into layer 3** (vendor), but someone writes the policy.

### Authorization engines

- **OPA (Rego), Cedar (Amazon Verified Permissions), OpenFGA / Auth0 FGA, Permit.io, Oso** all express layer 3 well: ownership, relationships, attributes, field rules.
- **Common assumption:** a developer writes the policy and changes the app to ask the engine. None of them knows, on day one, that ticket 13 belongs to Globex.
- **Moving toward learning:**
  - **Oso "Automated least privilege"**: observes authorization decisions, flags anomalies, recommends permission changes. **Private beta, access via a call with the CEO** (vendor docs, 2026-11). This is the closest commercial overlap with our claim. It appears to start from an Oso model already in place (unverified).
  - **AWS AgentCore Policy** (GA March 2026): natural-language policies compiled to Cedar, checked on identity and tool parameters at the gateway (vendor). Makes writing rules cheaper; does not discover them.
  - **Permit.io** generates default per-tool policies when an MCP server connects (vendor, unverified). Layer 2.

### MCP gateways

Per-identity, per-tool allow and deny in front of an unchanged API is a shipped feature at AWS, Microsoft, Cloudflare, Kong, IBM and others (PR #25). They stop at layer 2. AWS AgentCore Policy can inspect tool arguments, which is the first step toward layer 3, but the rule "ticket 13 belongs to Globex" still has to come from somewhere.

### Research

**Ote (OSDI 2026)** extracts the implicit access-control policy from Rails code. MACE (2014) and Passe (2014) inferred authorization from code and tests. Policy mining from logs (Xu and Stoller, 2014) warns that logs show only a lower bound of what users may do. Ote is the closest prior art for "learn the rules"; it uses code, not traffic, and Rails only.

### Honest read

- Identity vendors are **not** close to covering layer 3 for third-party legacy apps by themselves. They are close to covering it **if someone writes the model**, and Okta already owns an engine that can hold it.
- The direction of travel is clear: Microsoft, AWS and Oso all talk about "beyond identity" and runtime authorization. The gap is not that nobody sees layer 3. The gap is **who writes the rules for apps that never had them.**
- Oso's beta and F5's traffic-based BOLA model are the two products to watch. If either ships "learn and enforce object ownership for an unchanged app", our wedge shrinks to legacy fit and verification.

## 3. The gap we claim

**In legacy apps, the object-level rules were never written down in one place.** They are spread across `if` checks in controllers, SQL `WHERE` clauses, UI that hides buttons, and habits of support staff. Every tool in section 2 assumes the model exists, or that a developer will write it and change the app to call an engine. For an old PHP or Rails app with no one left who knows it, that is a project nobody funds.

**Our possible edge:** learn the object-level authority model automatically, from traffic (and later code), and enforce it in a door in front of the unchanged app.

What the learner in PR #26 shows (lab app, 11 endpoints, 10 scripted users, deterministic, no model call):

| Question | Result |
|---|---|
| Does a model learned from clean traffic stop the seeded flaws? | Yes. A1, A2, A3 and A5 were harmful in 10/10 windows without the door, and 0/10 with the learned model. Same as the hand-written model. |
| Does it break legitimate users? | 0 of 2,390 held-out legitimate requests denied; 0 of 134 first refunds denied. |
| How complete is it? | 80% of the hand-written rules. The missing 20% are permissions nobody used (for example an admin creating a ticket). They are blocked, never leaked: fail-safe, but an over-blocking risk for rare flows. |
| How much traffic does it need? | ~5 sessions per user reach 78%; 10 reach the 80% ceiling. |
| Where does it break? | **Poisoning of rare actions.** An attacker with ordinary accounts, active during learning, can teach the hardened learner a double refund (A3) at 2% of traffic, and with 3 accounts a `role` write (A2) at 0.5% and the debug endpoint at 1%. Common rules like ownership (A1) needed 40%. |

So: **learning from clean traffic works in the lab; poisoning of rare actions is the weak point.** Fixes to test next: learn from code as well as traffic (an Ote-style signal for rare actions), require human sign-off on rare or privileged rules, learn only from trusted accounts or staging traffic.

Limits to state out loud: one small lab app, our own traffic generator, no shared resources or delegated access, no real customer traffic.

## 4. Pitch wording

**Lead with:**
- "We learn who may touch which record in your app, from how your app is actually used, and enforce it in front of the app without changing its code."
- "Your identity stack tells you it's Dana. It can't tell you ticket 13 isn't hers. That fact lives in your data."
- "BOLA and broken access control are OWASP's number one. The engines to fix them exist. Writing the rules for an app nobody documented is the part nobody does. We do that part."
- "A learned object-level authority model for legacy apps, verified against real traffic."

**Avoid:**
- "Identity", "agent identity", "non-human identity". It puts us in the Okta / Entra / CyberArk / Astrix bucket, where we lose.
- "Zero trust for agents", "AI firewall", "MCP gateway". Crowded, and we'd be the smallest name.
- "Moving target" as the lead (see `CLAUDE.md` section 9: rotation is detection, not prevention).
- "Fully automatic" or "no false positives". The learner covers 80% and can be poisoned.
- "Replaces your authorization engine". We could *export* to OPA, Cedar or OpenFGA; position as the source of the model, not a competitor to the engine.

## 5. Interview questions (test whether the gap hurts)

1. In your last pentest or bug bounty, how many findings were "user A could see or change user B's data"? How were they fixed: a code patch per endpoint, or a central rule?
2. For your oldest customer-facing app, is there one place where someone could read "who may access which record"? Who would you ask if you needed it written down?
3. Do you use OPA, Cedar, OpenFGA, Oso or Permit today? For which apps, and why not the others? What did it cost to write the model?
4. If a tool produced that model from a week of your traffic, what would you need to see before letting it block requests in production? Who would sign off on a rule?
5. When your identity or WAF vendor pitches "agent security", what does it actually stop for you? Has anyone shown you it stops a cross-tenant read with a valid token?
6. Are AI agents, internal or partner, already calling these legacy apps' APIs? With which credentials and how much privilege?
7. If the tool blocked a legitimate but rare action (say, a once-a-year admin flow), how bad is that for you, and how fast would you need an override?

Signals that the gap is real: answers to 2 are "nowhere" or "one person", answers to 3 are "only new apps", and 4 has a concrete answer. Signals against: they already run an engine across legacy apps, or broken access control rarely shows up in their findings.

## Sources

- OWASP API Security Top 10 (2023): https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP Top 10, A01 Broken Access Control: https://owasp.org/Top10/A01_2021-Broken_Access_Control/
- Auth0 Fine Grained Authorization (vendor): https://auth0.com/fine-grained-authorization
- Okta Fine Grained Authorization webinar (vendor): https://www.okta.com/webinars/hub/next-generation-authorization-your-apps-introducing-okta-fine-grained/
- Microsoft Learn, authorization in Entra Agent ID: https://learn.microsoft.com/en-us/entra/agent-id/authorization-agent-id
- Microsoft Learn, inheritable permissions: https://learn.microsoft.com/en-gb/entra/agent-id/concept-inheritable-permissions
- Microsoft Security blog, "Authorization and Governance for AI Agents: Runtime Authorization Beyond Identity" (read in part): https://techcommunity.microsoft.com/blog/microsoft-security-blog/authorization-and-governance-for-ai-agents-runtime-authorization-beyond-identity/4509161
- Compass Security, Entra Agent ID from a security perspective: https://blog.compass-security.com/2026/06/entra-agent-id-from-a-security-perspective/
- Permit.io, "Agent Identity Is Not Agent Authorization" (vendor): https://www.permit.io/blog/agent-identity-vs-agent-authorization
- CyberArk Secure AI Agents (vendor): https://www.cyberark.com/resources/product-insights-blog/cyberark-secure-ai-agents · press: https://www.helpnetsecurity.com/2025/11/04/cyberark-secure-ai-agents-solution-2/
- AWS, Policy in Amazon Bedrock AgentCore GA (vendor): https://aws.amazon.com/about-aws/whats-new/2026/03/policy-amazon-bedrock-agentcore-generally-available
- AgentCore Policy overview: https://aws.github.io/bedrock-agentcore-starter-toolkit/user-guide/policy/overview.html
- Oso, automated least privilege (private beta, vendor): https://www.osohq.com/docs/get-started/automated-least-privilege
- Oso for Agents (vendor): https://www.osohq.com/docs/oso-for-agents/overview
- Startups, F5, Traceable, Salt, MCP gateways, Ote and other research: see sources in `docs/prior-art-authority-shaped-interfaces.md`.
