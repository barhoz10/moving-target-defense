# Decision log

Append-only. Format: `YYYY-MM-DD - decision - why - who`

2026-11-01 - PoC target = DVWA-style PHP app; wedge A (injection) first - small, sqlmap-friendly, fits the PRD's PHP input and is the easiest to prove - barshani100 (via Claude /poc-loop)
2026-11-01 - Build the STRUCTURE PoC via a Claude Code agent-team loop (/poc-loop) on poc/* branches, founders merge to main - keeps planner/builder/variant-generator/verifier/red-team/reviewer roles separate so every result is independently reviewed - barshani100
2026-11-01 - Finding: structural rotation is a replay / map-sharing DETECTION layer, not exploit prevention (M2+M3) - renaming behind a gateway does not expire public-layer recon; per-session rotation expires it and trips wires, but re-map is ~1 request and a bug-preserving control variant stayed fully exploitable once re-mapped - barshani100 (Claude PoC M2/M3)
2026-11-01 - Next PoC focus = isolation / least-privilege (M4) over more rotation - evidence says the value is in capability boundaries + the vuln fix, not in renaming (kill-risks A, B; Hugging Face case) - barshani100
2026-11-01 - Finding: data broker + least-privilege data window contains a live exploit (M-ISO) - same unpatched SQLi app leaked 6 credential tokens with full DB access and 0 behind the broker projection, with legit traffic unchanged - barshani100 (Claude PoC M-ISO)
2026-11-02 - Finding: deception + acting tripwire catches EXPLORING attackers (sqlmap burned on first probe) but NOT a beeline semantic agent that never touches bait (M5a/M5c); 0 false positives over 52 legit sessions - barshani100 (Claude PoC M5a/M5c)
2026-11-02 - Finding: in the 4-setup comparison (M5b), only the PATCH and the DATA BOUNDARY (broker projection) ever stopped exfiltration; rotation = detection + dumb-scanner cost, deception = early warning; the ONLY setup where a live exploit leaked 0 bytes with legit users unaffected is ALL (isolation+rotation+deception), credit to isolation - barshani100 (Claude PoC M5b)
2026-11-02 - [Decided-ish] Product story: value is the combination with ISOLATION as the load-bearing layer; leading reframe = "verified automatic hardening of legacy apps" (wedge A) with rotation/deception as detection add-ons; founders to ratify vs the moving-target framing before buyer calls - barshani100 (Claude recommendation)
