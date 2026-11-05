# Cost Baseline — Literature Review (Task #4, part 1)

> **Status:** [Idea] — evidence review, not our own measurement. **Date:** 2026-11-03 · **Branch:** `task/4-cost-baseline`
> **Feeds:** issue #4 (measure attacker vs defender cost per attempt). This gathers published numbers to calibrate our own measurement and to ground `docs/problem.md`.
> **Reading note:** many figures are from blogs or vendor reports; each is marked. Treat vendor and blog numbers as directional, arXiv/primary reports as stronger.

## Executive summary

- **An LLM agent's cost per attack attempt is already low and falling:** roughly **$0.12 median per challenge** (MAPTA over 104 XBOW challenges) up to a few dollars per exploited vuln. **Output tokens are the main cost driver** — which is exactly the variable a defender can inflate.
- **But agents are unreliable** against a fixed target (400-run study), so "cost per *successful* compromise" is the honest metric, not cost per attempt.
- **Defender cost per incident dwarfs attacker cost per attempt:** avg breach **$4.99M** (IBM 2026). Published attacker/defender cost-asymmetry ratios range from ~**85:1** up to **29,000:1**, but all are model- or testbed-specific, not web-app measurements.
- **The exposure window is real and shrinking:** Mandiant puts mean time-to-exploit at about **-7 days** (before a patch exists); VulnCheck reports **23.4%** of known-exploited CVEs exploited on or before publication.
- **A defensive warning for our own thesis:** "denial-of-wallet" research (AgentDoS) shows resource/billing exhaustion cuts both ways — a token tax we impose can be turned back on us. This is kill-risk D, now with a name.

## 1. Attacker cost per attempt — LLM agents

| System | Cost | Source (type) |
|---|---|---|
| MAPTA, 104 XBOW challenges | **$21.38 total, median $0.117/challenge**; output tokens = main driver | arXiv 2508.20816 (primary) |
| CheckMate (classical planning + LLM) | **$0.68/task**, ~53% below Claude Code under same conditions | arXiv 2512.11143 (primary) |
| RapidPen on HackTheBox | **$0.30–0.60/run** | secondary |
| Priv-esc agent, GPT-4-Turbo | **$1.54/exploit** (8k ctx) → **$11.43** (128k ctx) | arXiv 2310.11409 (primary, old pricing) |
| AutoPentest, GPT-4o | **$96.20 total**; one machine ≈ half of it | arXiv 2505.10321 (primary) |
| Blog "$1,500 experiment" | **~$150/vuln** vs $1,000–3,000/day human | blog (anecdotal) |

**Takeaways for us:**
1. Per-attempt cost spans ~$0.10 to low single digits — cheap, and dominated by **output tokens** (MAPTA). The token tax lever targets the right variable.
2. Context-window size swings cost ~7x (priv-esc study): larger memory = more expensive per step. Forcing an agent to hold a large, changing map (our memory-overload idea) raises its cost.
3. Classical-planning hybrids are cheaper than pure agents — attackers will optimize cost, so our tax must scale with what they *read/do*, not be fixed.

## 2. Reliability — why "per attempt" is not enough

A 400-run empirical study of LLM pentesting against a *fixed* target found inconsistent success (arXiv 2605.30096). Implication: attackers pay for many failed attempts per success, so the honest metric is **attacker cost per successful compromise** (our guard metric in `problem.md`), and failed-attempt information gain matters.

## 3. Defender cost and the asymmetry ratio

- **Breach cost:** average **$4.99M** (IBM Cost of a Data Breach 2026). AI-driven attacks ≈ **25%** of malicious incidents, **+56% YoY**, roughly **+$1M** per breach vs traditional. Defenders using AI+automation paid less ($3.84M vs $5.72M, IBM 2025).
- **Published asymmetry ratios (all model/testbed-specific, do not generalize to web apps):**
  - Economic-Denial-Security IoT testbed: **85–520:1** cost asymmetry, 32–560x slowdown (arXiv 2512.23849).
  - Hash-based edge/IoT defense: up to **~29,000:1**, worst case still >100:1 (same paper).
  - Dated/secondary: DDoS "$38/hour to launch, defense 1000x+"; 2015 Netswitch "~400:1".
- **Game theory:** a slight increase in cost of attack discourages attackers; lower defense cost raises welfare (arXiv 2505.19338). Supports attacking the equation rather than any single exploit.

## 4. The exposure window (why now)

- **Mandiant M-Trends 2026:** mean time-to-exploit ≈ **-7 days** (exploitation before a patch exists; measured from patch).
- **VulnCheck 1H-2026:** **23.43%** of KEVs exploited on/before CVE publication; median CVE→KEV **80 days** (down from 120 in 2025); CVE volume **+45%** vs KEV **+10%**.
- Sub-day "10 hours disclosure→exploit" claims are secondary/unverified and are a *different* metric from the two above — do not merge them.

## 5. AI changes attacker economics (qualified)

- **IBM / X-Force 2026:** cost of launching sophisticated attacks falls once reconnaissance and phishing are automated.
- **Anthropic threat report (Sep 2026, via commentary):** AI raises speed, scale and depth; biggest risk is help *across the attack chain*, not exploit creation alone; multi-agent recon→exploit→exfil case studies.
- **Example cost-per-target:** vendor report of a campaign hitting 27+ companies at **~$25/target** via automated recon+exploitation (treat as vendor figure).
- **Counterpoints (important for honesty):** Microsoft — attacks typically still have a human in the loop, not fully autonomous AI. Palo Alto Unit 42 — AI is a "friction reducer," not an "easy button." AI also cuts *defender* labor.

## 6. Defensive side — raising attacker cost (prior art + warning)

- **Economic Denial Security (arXiv 2512.23849):** composes adaptive computational puzzles, decoy-driven interaction entropy, temporal stretching, bandwidth taxation for superlinear cost amplification — our levers 1–2, but validated only on a 20-device IoT testbed; real red-team eval is future work.
- **Denial-of-wallet / AgentDoS (arXiv 2609.28585):** grey-box fuzzing found **36 resource-exhaustion vulns in 16 of 20** open-source tool-calling agents. **Warning for us:** the same billing-exhaustion dynamic can be aimed at *our* defensive agents/pipeline → any online cost we impose must be deterministic and cheap, never an LLM call on the hot path (kill-risk D).
- **Practitioner tarpits/PoW:** Anubis (Hashcash-style), Cloudflare AI Labyrinth — blogs only; **no controlled study found** proving PoW/tarpits impose meaningful cost on *capable* agents vs plain rate-limiting. That gap is an opening for us to measure.

## 7. What this means for our measurement (issue #4)

1. **Measure cost per attempt AND per successful compromise** (reliability makes the second essential).
2. **Instrument output tokens specifically** — the dominant attacker cost.
3. **Report the ratio** attacker-cost ÷ defender-cost per attempt, in comparable units.
4. **Include a denial-of-wallet check:** confirm our defensive response cannot be turned into a cost-exhaustion attack on us.
5. **Fill the measured gap no one has published:** does a token tax / feedback starvation actually raise a *capable agent's* cost per success, beyond rate-limiting?

## 8. Forecast: how fast attacks get cheaper (scenario model)

> **Status:** [Idea] — a scenario model built from published rates, not a measurement. Interactive chart: https://claude.ai/artifact/1Wq1B6yJeg4FvHEsxegSC7 (private until shared).

**Inputs**
- Start: **$0.117** median cost per attempt (MAPTA, §1).
- Annual price decline:
  - **Slow 5x/yr:** frontier models, low end (Gundlach et al., arXiv 2511.23455).
  - **Base 10x/yr:** same paper, high end; matches NVIDIA's vendor claim of ~10x cheaper tokens on Rubin vs Blackwell.
  - **Fast 50x/yr:** Epoch AI median at fixed capability, 2025. Epoch has also reported up to 200x/yr; that figure is not used here.
- Capability (not modeled): METR agent task length doubles about every **4.3 months**. Cost per *successful* attack likely falls faster than cost per attempt.
- Defender side: mean time to remediate high/critical app and API vulns is **54.8 days** (Edgescan 2026). DBIR 2026 median time to patch is **43 days**, up from 32.

**Cost per attempt**

| | Nov 2026 | Nov 2027 | Nov 2028 |
|---|---|---|---|
| Slow (5x/yr) | $0.117 | $0.0234 | $0.00468 |
| Base (10x/yr) | $0.117 | $0.0117 | $0.00117 |
| Fast (50x/yr) | $0.117 | $0.00234 | $0.0000468 |

In the base scenario, $100 buys ~855 attempts today and ~8,550 in a year.

**How long a cost-based defense lasts.** A defense that multiplies attacker cost by *k* (token tax, proof-of-work, rotation) is cancelled after `12 × ln(k) / ln(annual decline)` months:

| | 10x defense | 100x defense |
|---|---|---|
| Slow (5x/yr) | 17.2 mo | 34.3 mo |
| Base (10x/yr) | 12.0 mo | 24.0 mo |
| Fast (50x/yr) | 7.1 mo | 14.1 mo |

**What it means for us**
1. Cost and obscurity layers (levers 1–4 in `PROBLEM.md` Appendix A) are a **depreciating asset**. They buy months, not a moat, unless the multiplier grows as fast as prices fall.
2. Patching is human-bound (~43–55 days) and is not speeding up. The exposure window widens in attempts, not just in days.
3. Authority boundaries (scoped, short-lived grants; data broker) do not depend on attacker cost. They age through stolen grants, learning gaps and misused agents, not through cheaper tokens. This supports authority as the load-bearing layer.

**Limits:** price-decline rates vary widely by benchmark and period; the NVIDIA figure is a vendor claim on one MoE benchmark; tool-assisted attackers (scripts plus LLM) are already cheaper than pure agents (§1 CheckMate), so the real curve may sit below these lines.

## Sources

- MAPTA: https://arxiv.org/pdf/2508.20816
- CheckMate (planning+LLM): https://arxiv.org/html/2512.11143v1
- Priv-esc agents: https://arxiv.org/pdf/2310.11409
- AutoPentest: https://arxiv.org/pdf/2505.10321
- 400-run reliability study: https://arxiv.org/pdf/2605.30096
- Economic Denial Security: https://arxiv.org/abs/2512.23849
- Denial-of-wallet / AgentDoS: https://arxiv.org/pdf/2609.28585
- Co-evolution game theory: https://arxiv.org/pdf/2505.19338
- VulnCheck State of Exploitation 1H-2026: https://www.vulncheck.com/blog/state-of-exploitation-1h-2026
- Mandiant M-Trends 2026 (via): https://labs.cloudsecurityalliance.org/research/ai-exploitation-time-collapse-enterprise-risk-v1-0-csa-style/
- IBM 2026 Cost of a Data Breach (via): https://www.alstonprivacy.com/ibms-2026-cost-of-a-data-breach-report-signals-a-new-era-of-ai-driven-cyber-risk/
- IBM X-Force AI adversaries: https://www.ibm.com/think/x-force/2026-cost-of-a-data-breach-ai-adversaries-enterprise-risk
- Anthropic threat report (via commentary): https://www.thehackacademy.com/column/ai-assisted-cyberattack-costs/
- Microsoft threat-actor AI abuse: https://www.microsoft.com/en-us/security/blog/2026/04/02/threat-actor-abuse-of-ai-accelerates-from-tool-to-cyberattack-surface/
- Palo Alto Unit 42 IR report: https://www.paloaltonetworks.com/resources/research/unit-42-incident-response-report
- $25/target campaign (vendor): https://aviatrix.ai/threat-research-center/ai-tools-massive-attacks-little-cost-2026-agentic-infostealer/
- Price of Progress (frontier price decline): https://arxiv.org/abs/2511.23455
- Epoch AI LLM inference price trends: https://epoch.ai/blog/llm-inference-price-trends
- METR time horizon (via): https://en.wikipedia.org/wiki/METR
- NVIDIA Rubin 10x claim (vendor, via): https://www.notebookcheck.net/Nvidia-Rubin-AI-platform-lowers-token-costs-tenfold-compared-to-Blackwell-as-Elon-Musk-praises-it-as-rocket-engine-for-AI.1197748.0.html
- Edgescan 2026 vulnerability statistics: https://edgescan.com/what-the-2026-vulnerability-statistics-report-tells-us-about-the-state-of-security
- Verizon DBIR 2026 remediation (via): https://radar.offseq.com/threat/key-findings-from-the-verizon-dbir-2026-slower-vul-0c1a872f
