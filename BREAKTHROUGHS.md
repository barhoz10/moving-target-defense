# Breakthroughs

> A log of the turning points in how we understand the problem, in order. Each entry records a shift in thinking, not a decision. Decisions go in `DECISIONS.md` once both founders agree.

## 1. Transform the layers so the attacker wastes compute (2026-11-01)

We started from this: the internet is built in layers, and those layers contain many security holes. How do we transform them so the adversary has to spend a lot of compute, and the problem becomes harder for them?

## 2. The adversary runs cyber operations, not just attacks (2026-11-03)

We then reached a new understanding. There are next-generation attacks whose sophistication is outside the box. An adversary that knows everything can effectively become anything, which takes it outside the scope of classic cyber.

We concluded that the adversary can run a **cyber operation**, not only research. Running a cyber operation includes research, but it spans different domains and areas of expertise. So the problem is defending against **cyber operations**.

## 3. Protocols don't matter to agents (2026-11-04)

Protocols and API types have no meaning for agents, because the agent adapts itself. The beauty is that you can invent a protocol on the fly and the agent will know how to connect.

So security cannot live in the format of an interface. It has to live in **what the interface lets you do**. And how an agent adapts to a new protocol also tells us **how strong it is**.

## 4. The missing piece is the authority model nobody wrote (2026-11-04, proposed)

> Proposed, not yet agreed. It depends on the real-app test (VAmPI) and on the problem interviews.

The door that enforces "what you are allowed to do" already exists in the market. What is missing is the rules it should enforce. Legacy apps never wrote down in one place who may touch which record, which fields, and which actions happen only once. That is why identity tools and authorization engines can't help them: they all assume someone already wrote the rules.

That model can be learned automatically, from the app's code and from how the app is actually used, and then enforced in front of the app without changing it.

