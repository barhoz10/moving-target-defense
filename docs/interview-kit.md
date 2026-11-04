# Problem-Interview Kit: 10 Interviews in 2 Weeks

> **Status:** [Idea]. This is a working tool for customer discovery, not a decision. **Date:** 2026-11-04 · **Interviews:** Bar · **Review:** infiBoy · **Window:** 2026-11-04 to 2026-11-18
> **Tests:** R16 in `docs/STRATEGIC_RISK_REGISTER.md` (no reachable buyer with urgent, budgeted pain), plus R01, R03, R12 and R13.
> **Built from:** `docs/authority-shaped-interfaces.md` ([PR #21](https://github.com/barhoz10/moving-target-defense/pull/21)), `docs/VISION_2027.md` ([PR #20](https://github.com/barhoz10/moving-target-defense/pull/20)), `docs/PROBLEM.md` ([PR #18](https://github.com/barhoz10/moving-target-defense/pull/18)), `docs/MARKET_SELECTION_AND_GTM_2026-11.md`, and the lab in `projects/authority-lab/` on branch `poc/e1-legibility`. On 2026-11-04 that branch existed only locally and had not been reviewed.

## TL;DR

1. **Ten 20-minute problem interviews:** 5 security buyers (segment A) and 5 product or platform teams that are building agent access to their SaaS product (segment B).
2. **We study their pain, not our idea.** Ask about real past events: the last multi-step incident, which agents act with real permissions, what they use today and where it fails, who decides, and who pays.
3. **No solution talk until the last 3 minutes.** Then comes a 2-minute "agent door" demo, shown only if they described a relevant pain. It must be honest: the lab shows the generated interfaces behave like the original app. It does **not** yet show that they stop attacks.
4. **Score every interview on the same day** with one rubric (§6). The decision rules in §6.3 are set before the first interview, so nobody can bend them to fit the results later. Both founders confirm them in this PR.
5. **Results feed R16** at the Monday risk reviews on 2026-11-09 and 2026-11-16.

## Contents

1. What we are testing
2. Who to talk to
3. Outreach messages
4. Interview script (20 minutes)
5. Note template (one page per interview)
6. Analysis rubric and decision rules
7. The 2-minute agent door demo
8. Tracking table
9. Two-week plan
10. Privacy and handling rules

---

## 1. What we are testing

**The current direction (not decided):** attackers can now run cheap, AI-driven, multi-step operations. So security has to live in what each actor is allowed to do, not in secrecy or in the attacker's cost. The concept we might build is an **agent door**: every AI agent gets its own interface, generated from its permissions, so anything it isn't allowed to do doesn't exist in its language.

None of this matters if nobody has the pain. These interviews test the pain, not the concept.

| # | Hypothesis | Evidence for | Evidence against | Risk |
|---|---|---|---|---|
| H1 | Companies already let AI agents act with real permissions (change records, move money, send messages, run code), not only read | They name specific agents and what each one can change | Agents only read, or are kept away from production | R01, R03 |
| H2 | The incidents that hurt take several steps, and no single tool saw the whole chain | A recent story with several steps and a real cost | Incidents take one step (one leaked password, one misconfiguration) and current tools caught them | `PROBLEM.md` v2 |
| H3 | Security leaders have urgent, budgeted pain about what agents and integrations can do | A named owner, a budget line, a deadline, money already spent | "Someday", no owner, no budget | R16 |
| H4 | For SaaS teams, the question "what could an agent do?" blocks or slows opening the product to agents, so a safe agent door is something they would buy to grow | A delayed or narrowed launch, customer security reviews asking about agents | Existing OAuth scopes and tool lists are enough, or the blocker is something else (cost, accuracy, legal) | R16, R13 |
| H5 | Today's tools (roles, scopes, gateways, allow-lists) fall short here in ways people can describe | A specific failure, or something they built themselves | "Our current setup handles it" | R13 |
| H6 | Buyers would let something sit in front of their product for agent traffic | Conditions they could meet, such as staging first or watch-only mode | A flat refusal to put anything in the request path | R12 |

**Evidence against counts as much as evidence for.** Write it down first.

**Known limits of this round:**
- We screen for companies that already use agents. So H1 can tell us how deep the problem goes where agents exist, but not how common agents are.
- Warm intros are polite. Weigh what people commit to (time, introductions, access, money) far more than what they say.
- The interviewer wants this to work. That is why the rubric anchors are concrete and the decision rules are fixed in advance.
- Ten interviews can kill a weak idea faster than they can prove a strong one.

## 2. Who to talk to

**Target:** 10 interviews, **5 in segment A and 5 in segment B**. After the first 4 (two of each), check the balance. If one segment is clearly empty, move its slots to the other segment and write down why.

### Segment A: security buyers

| | |
|---|---|
| **Roles** | Head of application security or AppSec lead; CISO or head of security (in smaller companies, often the same person); SOC lead or incident-response lead; security architect |
| **Company types** | B2B SaaS companies of about 30–500 employees (the working target profile in `MARKET_SELECTION_AND_GTM_2026-11.md`); mid-sized fintech and insurtech; any company that owns its software and has started letting AI agents act inside it (support agents that issue refunds, coding agents with repository and cloud access, finance or operations automations) |
| **Must have** | Hands-on responsibility for application security or incidents, plus at least one AI agent or automation with write access in production, or one planned within 6 months |
| **Best if** | They handled an incident or near miss with more than one step in the last 18 months |

### Segment B: product and platform teams building agent access

| | |
|---|---|
| **Roles** | Product manager or head of product for AI, integrations or the API; platform or API engineering lead; the tech lead who built the MCP server or agent integration; CTO or VP Engineering at a smaller SaaS company |
| **Company types** | B2B SaaS with a public API that has shipped agent access or is building it (an MCP server, an agent API, a "connect your AI assistant" feature): CRM, helpdesk, HR and payroll, billing and invoicing, project management, developer tools; vertical SaaS whose customers ask for agent access; integration and automation platforms |
| **Must have** | Shipped agent access in the last 6 months or is actively building it for the next 6, and owns it or built it |
| **Best if** | A launch was delayed, narrowed or blocked over what agents could do, or a customer's security team asked hard questions about it |

### Both segments

- **Pairs are gold.** If you reach both the security lead and the agent-access owner at the same company, take both. Log them as two interviews and link their IDs. Hearing "who decides" from both sides is very useful.
- **Don't count these toward the 10:** people at agent-security or API-security vendors (they are competitors; still useful for market intel), investors, and advisors with no buying role. Log them as expert calls with IDs M1, M2, and so on.
- **Where to find people:** warm intros first (each founder's network, investors' portfolio companies, former colleagues). Next, companies that have publicly announced an MCP server or agent integration (product changelogs, public lists of MCP servers). Then security and AI-engineering meetups and online communities. `docs/PILOT_PROSPECTS_IL_US_2026-11.md` lists candidate companies, but it was built for the earlier moving-target wedge, so check each one against the criteria above.
- **Volume:** plan on about 3 contacts for every interview, and more for cold messages. That's a rule of thumb, not a measured rate. So about 30 contacts, 15 per segment.
- **Region:** Israel is fastest. Try for at least 2 interviews outside Israel, so the results don't describe only one market.

## 3. Outreach messages

Keep it short and personal: research framing, 20 minutes, no pitch. Fill in the bracketed parts and keep only the line for the person's segment. Send it from a personal account, not a company page.

### English

> **Subject:** 20 minutes on AI agents and permissions? (research, no pitch)
>
> Hi [first name],
>
> I'm Bar, co-founder of an early-stage startup. We're researching how companies deal with AI agents that act with real permissions: reading customer data, changing records, moving money.
>
> [A: I'd love to hear how your security team handles this today, and what your incidents look like when they take more than one step.]
> [B: I saw that [company] is opening its product to AI agents (MCP or similar), and I'd love to hear what made that hard.]
>
> Could we talk for 20 minutes in the next two weeks? It's research, not a sales call: no pitch, and we won't quote you or your company by name. If you're curious, I can show you a small research prototype at the end, but only if you want. I'm also happy to share what we learn across all the interviews.
>
> Thanks,
> Bar

**One follow-up, after 4–5 working days:**

> Hi [first name], just bumping this in case it got buried: 20 minutes, no pitch. If this isn't your area, who would you suggest I ask?

### Hebrew (for Israeli contacts)

The Hebrew text avoids gendered verb forms, so it works for any sender and any recipient. Keep it that way when you edit it.

> **נושא:** 20 דקות על סוכני AI והרשאות? (מחקר, בלי פיץ')
>
> היי [שם],
>
> אני בר, ממייסדי סטארטאפ קטן שנמצא בשלב מחקר. המחקר שלנו עוסק בשאלה איך חברות מתמודדות עם סוכני AI שפועלים עם הרשאות אמיתיות: קוראים מידע של לקוחות, משנים רשומות, מעבירים כסף.
>
> [A: אשמח לשמוע איך צוות האבטחה אצלכם מתמודד עם זה היום, ואיך נראה אצלכם אירוע אבטחה כשהוא מתפרס על כמה שלבים.]
> [B: ראיתי ש-[חברה] פותחת את המוצר לסוכני AI (MCP או משהו דומה), ואשמח לשמוע מה היה קשה בדרך.]
>
> יש לך 20 דקות לשיחה בשבועיים הקרובים? זה מחקר ולא שיחת מכירה: בלי פיץ', ולא נצטט אותך או את החברה בשם. אם יש סקרנות, בסוף השיחה אפשר להציג אב-טיפוס מחקרי קטן, רק אם מתאים. ואשמח לשתף את מה שנלמד מכל השיחות.
>
> תודה,
> בר

**Follow-up (once):**

> היי [שם], רק להקפיץ את ההודעה למקרה שנקברה: 20 דקות, בלי פיץ'. ואם זה לא התחום שלך, למי כדאי לפנות?

## 4. Interview script (20 minutes)

### Rules for the interviewer

- **Talk less than a fifth of the time.** Silence is fine; let them fill it.
- **Ask about the past, not the future.** "Tell me about the last time…" beats "Would you…?"
- **Get specifics:** when, how many steps, how long, what it cost, who was involved.
- **Follow strong feeling:** "Tell me more about that."
- **Don't describe our idea before minute 17,** even if they ask. Say: "Happy to show you something at the end. First I want to make sure I learn from you."
- **Compliments and "that's interesting" are not evidence.** Time, money, introductions and access are.
- **Stop at 20 minutes** unless they offer more: "We're at time. Do you have 5 more minutes, or should we stop here?"
- If infiBoy can join, one founder asks and the other writes.

**Must-ask questions if time runs short:** Q4, Q5, Q6 (all three), Q7–Q8, Q11, Q13, Q17.

| Time | Block | Tests |
|---|---|---|
| 0:00–1:00 | Opening | Consent |
| 1:00–3:00 | Their world | Context |
| 3:00–8:00 | The last multi-step incident | H2, pain |
| 8:00–12:00 | Agents with real permissions, plus the three agent door questions | H1, H4 |
| 12:00–15:00 | What they use today and where it fails | H5 (R13) |
| 15:00–17:00 | Who decides and who pays | H3 (R16) |
| 17:00–20:00 | Solution time: 2-minute demo, then 1 minute of reaction and close | H6 (R12), commitment |

### 0:00–1:00 Opening

> "Thanks for making the time. We're researching how companies handle AI agents and automations that act with real permissions. I'm not selling anything; I'm here to learn from your experience, and real stories help most, even messy ones. Is it OK if I take notes?"
> (If you want to record:) "Is it OK if I record, only for our own notes? We delete the recording once the notes are written. We won't quote you or your company by name."

### 1:00–3:00 Their world

1. "What do you own day to day, and what does your team look like?"
2. "Roughly how big is the company, and what does the product do?" (Skip it if you already know.)
3. *B only:* "Where is agent access on your roadmap: shipped, being built, or being discussed?"

### 3:00–8:00 The last multi-step incident (pain first)

4. "Tell me about the last security incident or near miss that took more than one step. Someone or something got in somewhere, moved on to something else, and then did damage or almost did."
   - **Probes:** "How did you find out, and how long after it started?" · "What were the steps?" · "What did it cost: hours, money, customers?" · "Which step, if it had been blocked, would have ended it?" · "What changed afterwards?"
   - **B variant,** if there is no security story: "Tell me about the last time an integration, API key or automation did something it shouldn't have, or a customer's security team pushed back on your API or agent access."
   - **If nothing comes to mind,** offer one neutral example: "a phished login that led to an API token, and then to a bulk data export". **Mark the answer as prompted** in the notes.
   - **Listen for:** several systems involved, a long time to detect, a stolen or over-broad key, "we only found out because…".

### 8:00–12:00 Agents acting with real permissions

5. "Which AI agents or automations act in your systems today with real permissions, meaning they can change records, move money, send messages or run code?"
   - **Probes:** "Who approved that access, and how narrow is it?" · "Has one ever done something it shouldn't have, even by mistake? What happened?" · "Today, how would you know if an agent did something it was allowed to do but that caused harm?"
   - **Listen for:** shared admin keys, agents running on a person's account, "we turned it off after…", no record of what the agents did.
6. **The three agent door questions** (from §9 of `docs/authority-shaped-interfaces.md`). Ask all three in both segments; segment A answers for their own company's product, or for outside agents they let into their systems:
   - **"Are you building agent access (MCP or similar) to your product? What stops you?"**
   - **"What would an agent have to be prevented from doing before you'd open it up?"**
   - **"Who owns that decision: product, platform or security?"**
   - **Listen for:** a launch waiting on security review, customers asking for agent access, a list of "never" actions (refunds, deletes, exports, permission changes).

### 12:00–15:00 What they use today and where it fails

7. "What do you use today to control what agents and integrations can do?" Don't name tools first. Common answers: roles and single sign-on, OAuth scopes and API keys, an API gateway, a web firewall or bot protection, logs and alerts, a newer AI-security or MCP-gateway product, human approval steps, and code they wrote themselves.
8. "Where did that fall short the last time it mattered?"
9. "What have you built yourselves for this?" A homegrown workaround is the strongest sign of a need nobody meets yet.
10. "What did you look at and decide not to buy? Why?"

### 15:00–17:00 Who decides and who pays

11. "If you decided to fix this next quarter, who would make the call? Who else would have to agree?"
12. "Whose budget would pay for it: security, platform or engineering, or product?"
13. "Have you bought anything in this area in the past year? Roughly what does something like that cost you per year?" Ask about past spending; never suggest a price.
14. "What would have to happen for this to move to the top of the list?" Listen for an incident, a big customer's demand, an audit or the board.

### 17:00–20:00 Solution time (the last 3 minutes)

- **If they described a relevant pain:** "Thank you, this is exactly what I needed. Can I show you something small we're testing? It takes two minutes, and I'd love your honest reaction, including where you think it's wrong." Then run the demo (§7).
- **If they didn't:** skip the demo and use the time for Q17.

15. "Would that have changed anything in the story you told me? Why, or why not?"
16. "What would you need to see before you'd let something like this sit in front of your product?"
17. "Who else should we talk to about this? Could you introduce us?" Then thank them and promise to send the summary.

## 5. Note template (one page per interview)

Fill it in within an hour of the call, before the next one. Copy this block once per interview.

```markdown
### Interview [ID] | Segment [A or B] | [YYYY-MM-DD] | Script v[1]

- Role: [role] · Company type: [type, size band, region] · Source: [warm / cold] · Interviewer(s): [..]
- Consent: notes [yes/no] · recording [yes/no; deleted on YYYY-MM-DD] · OK to quote anonymously [yes/no]

**Top pain, in their words (one line):**

**The last multi-step incident** (what happened, the steps, time to detect, cost, the step that would have ended it; mark it if prompted):

**Agents acting with real permissions** (which agents, what they can change, who approved it, anything that went wrong):

**Agent door answers:**
- Building agent access? What stops them:
- What an agent must be prevented from doing:
- Who owns the decision:

**Today's tools and where they fail** (include anything homegrown, and anything they rejected and why):

**Who decides, who pays, past spending, what would make it urgent:**

**Demo reaction** (only if shown; kept separate, and it never changes the scores):

**Commitment offered** (introduction, second call, staging access, design-partner time, money):

**Best quotes** (verbatim, up to 3, tagged [pain] [money] [workaround] [objection]; nothing that identifies the person or the company):
1.
2.
3.

**What contradicted our assumptions:**

**Scores (§6):** Pain _ · Urgency _ · Budget _ · Tools gap _ · Decision owner _ · Commitment _ → Qualified: yes / no

**Follow-up** (what, who, by when):
```

## 6. Analysis rubric and decision rules

### 6.1 Scores (0–3, based on evidence, not on tone)

| Dimension | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| **Pain** | No story, only hypotheticals | A real story, but small or rare | A specific, recent story with a real cost (hours, money, customers) | Repeated or severe, and they have already spent time or money on it |
| **Urgency** | "Someday" | On a wish list | In this year's plan | In this quarter's plan, or a deadline from a customer, an auditor or the board |
| **Budget** | No money and no owner | They would have to find budget | A budget line exists for this area (AI, agent or API security, or the agent platform itself) | They already pay for something here that falls short, or money is set aside now |
| **Tools gap** | Current tools solve it | Minor gaps | A clear failure they can describe | They built their own workaround |
| **Decision owner** | Unknown | Vague ("probably security") | A named role, but the process is unclear | A named role with a known process and timeline, and they are that person or can introduce us |
| **Commitment** | Nothing | "Send me the summary" | An introduction made or a second meeting booked | Staging or test access, design-partner time, or money |

**Quotes** get no score. Capture up to 3 verbatim lines and tag each one: [pain], [money], [workaround] or [objection].

### 6.2 Scoring rules

- Score on the same day, from the notes, before discussing the interview with anyone.
- Score Pain, Urgency, Budget, Tools gap and Decision owner only from minutes 0–17. Score Commitment from what they actually offer or do at any point in the call (an introduction made, a meeting booked), not from promises. Reactions to the demo are recorded separately and never raise a score.
- If you're unsure between two scores, take the lower one.
- If the story only came out after we offered the example, it's marked prompted and Pain can't go above 2.
- infiBoy scores at least 3 interviews from the notes alone, without seeing Bar's scores. If the two differ by more than 1 point on any dimension, discuss it and sharpen the wording of that row.

### 6.3 Decision rules (proposed; both founders confirm them before the first interview)

- **Qualified pain** = Pain ≥ 2, Urgency ≥ 2, Budget ≥ 2 and Decision owner ≥ 2. That is what R16 asks for: urgent, budgeted pain with a buyer we can reach.
- **Per segment (5 interviews):**
  - **Signal:** 3 or more qualified interviews, and at least 2 commitments at level 2 or higher. Keep the segment; the next step is design-partner conversations.
  - **No signal:** 0 or 1 qualified. This segment, as defined here, doesn't show urgent, budgeted pain. Record it against R16 and change the segment or the problem statement before building more.
  - **Anything in between:** sharpen the screening and run 5 more interviews in this segment before deciding.
- **Patterns beat single scores:** the same pain, in similar words, from 3 or more people matters more than any one high score.
- **Small sample:** five interviews per segment show a direction, not proof.

### 6.4 After all 10

1. For each segment, list the qualified interviews and the commitments.
2. Group the top pains: what repeats, and in whose words.
3. Count: multi-step stories (H2); agents with write access (H1); who owns the decision, whether security, platform or product (H3, H4); the tools named and how they failed (H5); the conditions for letting something sit in front of the product (H6).
4. Write a one-page summary that uses interview IDs only, and update R16 (plus R01, R03, R12 and R13, wherever the evidence speaks to them) in `docs/STRATEGIC_RISK_REGISTER.md` and [Issue #12](https://github.com/barhoz10/moving-target-defense/issues/12).

## 7. The 2-minute agent door demo

Show it only in the last 3 minutes, only if the person described a relevant pain, and only after they say yes. It is a research prototype, not a product.

### 7.1 What it is built on

The lab in `projects/authority-lab/` on branch `poc/e1-legibility`, with its `README.md` and `results/` folder. On 2026-11-04 that branch was local only: not on GitHub and not reviewed. The lab app is a toy multi-tenant support desk (11 actions, 2 tenants, 9 customers, 15 tickets). An interface compiler turns a random seed into a fresh language (in the design, every agent session gets its own), and a gateway (the agent door) translates that language for the unchanged app. No AI model is involved in making the languages.

### 7.2 Prepare before the interviews

- Turn the snippets below into 3 static screens (one slide each, or a single text file). **Never run code or models live** during an interview.
- Before each interview, check `projects/authority-lab/results/` for `E1_RESULTS.md`. If it exists and both founders have seen it, replace the E1 line on screen 3 with its verdict for each model, including the number of runs. If E1 failed, say so plainly.
- For a narrow permission, show only the list of operations (screen 2), not the full generated description. That description still opens with fixed text that mentions refunds, even when refunds aren't in the language. It needs a fix in the lab first.

### 7.3 Script

**0:00–0:15, frame it:**

> "This is a research prototype on a toy app, not a product. I'd love your gut reaction, including where you think it's wrong."

**0:15–0:50, screen 1: the same action in two languages**

What an agent gets today (the app's own API):

```
POST /api/tickets/<ticket id>/refunds
Authorization: Bearer <token>

{"amount": 49}
```

What the same agent gets at the agent door (one generated language, lab seed 4):

```
POST /kato/
X-Fadamu-Seal: <session token>

{"datu": "feni", "nuzi": {"kepeve": "ge-7f3qma", "tifedo": 49}}
```

> "It's the same refund, and the app behind it is unchanged. But this language was made up for this one session: the words, the layout, even the header. A ticket is a reference like `ge-7f3qma` that only works in this session, so the agent can only point at things it has already been shown. The app's real routes are refused at this door."

(`ge-7f3qma` is an example. Real references are random for each session.)

**0:50–1:20, screen 2: the idea we test next**

```
Agent is allowed to:    read tickets, add comments
Its language contains:  3 operations (list tickets, read a ticket, add a comment)
Not in its language:    refunds, opening, changing or searching tickets, customer lookup, profile changes
```

> "The real point is the next step: build the language from what the agent is allowed to do. An agent that's only allowed to read tickets and comment gets three operations, and its language has no refund operation at all. That's the idea: you can't ask for something your language has no word for. The compiler can already produce this narrower language, but we haven't yet tested whether it stops real attacks."

**1:20–2:00, screen 3: what the lab shows, and what it doesn't yet** (say the bold parts; leave the rest on screen for them to read)

What the lab shows so far (as of 2026-11-04, `results/verify_languages.md`, `results/selftest.md`, `results/README.md`):
- **20 of 20 generated languages,** in 4 different styles, gave the same results and left the same final database as the original API in a 17-step scripted run. No AI model was involved.
- **In all 20,** a call using the app's original route, and one using an original operation name, were both refused at the agent door.
- **The checks catch errors when they should:** 16 of 16 deliberate translation bugs were caught, and 7 of 7 deliberately wrong task results were flagged.
- **A first small agent test passed 15 of 15 runs.** That was after we fixed a bug in our own test setup; the earlier pilot was set aside.

What it doesn't show yet:
- **That AI agents use these languages reliably.** The full test (E1: 138 runs per model, planned for 3 model sizes) started on 2026-11-04; there are no results yet. Its proposed pass lines were set in advance: at least 95% of the success the agents reach on the original API, at most 30% more tokens, and a valid first call within 3 tries (median).
- **That leaving actions out of an agent's language stops attacks** (E2). In the lab, every agent still gets all 11 actions.
- **Anything on a real app,** with real traffic or a real attacker. Nobody has attacked the agent door yet.
- **That this is new.** Per-agent tool lists in MCP servers and gateways may already cover much of it (R13). We are checking.

> "So we know we can generate these interfaces and check that they behave exactly like the original. We don't yet know whether agents use them reliably, or whether they stop real attacks. That's what the next few weeks are for."

Then go straight to Q15–Q17.

### 7.4 Honest answers to likely questions

| They ask | Say |
|---|---|
| "Does it stop attacks?" | "We don't know yet; that's the next experiment. So far we've only shown, in a lab, that the interfaces behave exactly like the original app." |
| "Isn't this just scoped tokens or per-agent tool lists?" | "Maybe partly, and we're checking. What do you use today, and where does it fall short?" (This turns it back into a problem question.) |
| "Won't agents get confused by a made-up language?" | "That's exactly our first test. A small early run passed; the full run isn't finished." (Update this answer once `E1_RESULTS.md` exists.) |
| "Can we try it?" | "Not as a product yet. We'd be glad to share the results once the next test is done, and if it holds up, to talk about a test on a staging copy." (Log this as a commitment.) |
| "What does it cost?" | "We don't have pricing. What do you pay today for the closest thing?" |

### 7.5 Never say

"It's proven" or "it works" about protection, "unhackable", "stops AI attacks", "attackers can't do anything", "works on any app", "no one else does this", or anything about other interviewees.

## 8. Tracking table

Use IDs only. Keep the mapping from ID to person outside the repo (§10). "Qualified" follows §6.3.

| # | ID | Segment | Role | Company type | Date | Top pain (their words) | Qualified? | Follow-up |
|---|---|---|---|---|---|---|---|---|
| 1 | A1 | A: security | | | | | | |
| 2 | A2 | A: security | | | | | | |
| 3 | A3 | A: security | | | | | | |
| 4 | A4 | A: security | | | | | | |
| 5 | A5 | A: security | | | | | | |
| 6 | B1 | B: product / platform | | | | | | |
| 7 | B2 | B: product / platform | | | | | | |
| 8 | B3 | B: product / platform | | | | | | |
| 9 | B4 | B: product / platform | | | | | | |
| 10 | B5 | B: product / platform | | | | | | |

Expert calls (M1, M2, and so on) go in a separate list and don't count toward the 10.

## 9. Two-week plan

| When | What |
|---|---|
| Wed 2026-11-04 to Thu 2026-11-05 | infiBoy reviews this kit, and both founders confirm the §6.3 decision rules. Bar builds a list of about 30 contacts (15 per segment), warm intros first, and prepares the 3 demo screens. |
| Thu 2026-11-05 to Sun 2026-11-08 | Send the outreach and book the first interviews. |
| Sun 2026-11-08 to Tue 2026-11-17 | Interviews, about one per working day. Notes and scores within an hour of each call. One follow-up per contact after 4–5 working days. |
| After interview 4 | A 15-minute check: are the questions working? Is one segment empty? Change the script at most once, and record the version (v1 or v2) in each note. |
| Mon 2026-11-09 and Mon 2026-11-16 | Risk-register reviews: report the number of interviews, how many qualified so far, and early patterns under R16. |
| Tue 2026-11-17 to Wed 2026-11-18 | Check the scores, apply §6.3, write the one-page summary, and update R16 and Issue #12. |

This leaves time before the kill date in `CLAUDE.md` §9 (around early December 2026), when both the interview results and the E1/E2 lab results should be in.

## 10. Privacy and handling rules

- The repo holds only IDs, roles and company types: no names, company names, emails, phone numbers or profile links.
- Keep the mapping from ID to person, and the raw notes, somewhere private that both founders can open, outside the repo.
- Quotes in the repo must not identify the person or the company. Remove product names, plus exact amounts and dates that point to a known incident.
- Ask before recording, and delete recordings once the notes are written.
- If someone shares something sensitive and asks to keep it out, keep it out of all notes.
- If someone offers access to a system, thank them and follow up in writing. Never test anything without written authorization; tests run only on environments we own or are explicitly authorized to use (`docs/STRATEGIC_RISK_REGISTER.md`, research controls).
