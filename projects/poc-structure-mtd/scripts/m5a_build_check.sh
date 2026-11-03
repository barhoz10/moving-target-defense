#!/usr/bin/env bash
# M5a builder build-check: deception + tripwire ENFORCEMENT on the :8094
# deceptive door (ORIGINAL app, SESSION_PINNING=1 DECEPTION=1 ENFORCE=1).
#
# Reproduces verify/logs/m5a_build_check.txt. Bring the stack up first:
#   docker compose -f projects/poc-structure-mtd/docker-compose.yml up -d --build
#   projects/poc-structure-mtd/scripts/m5a_build_check.sh
#
# All gateways are reached over 127.0.0.1 loopback only; the lab targets stay on
# internal networks with no host route (the attacker container is on `noegress`,
# internal:true). Enforcement is deterministic gateway logic -- NO per-request
# LLM call (CLAUDE.md kill-risk D, AI off the request path).
#
# Exit 0 if every PASS check passed, 1 otherwise.
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HERE/verify/logs/m5a_build_check.txt}"
DC=(docker compose -f "$HERE/docker-compose.yml")
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
FAILS=0
B=http://127.0.0.1:8094

exec > >(tee "$OUT") 2>&1
ok()  { echo "  PASS: $*"; }
bad() { echo "  FAIL: $*"; FAILS=$((FAILS+1)); }
hdr() { printf '\n------------------------------------------------------------\n%s\n------------------------------------------------------------\n' "$*"; }

# parse_home <htmlfile> -> "PAGE LOOKUP ID GUEST"
parse_home() {
  python3 -I - "$1" <<'PY'
import re,sys
h=open(sys.argv[1]).read()
m=re.search(r"\?(s_[0-9a-f]+)=(s_[0-9a-f]+)&(s_[0-9a-f]+)=1", h)
g=re.search(r"\?s_[0-9a-f]+=(s_[0-9a-f]+)'>s_", h)
print(m.group(1), m.group(2), m.group(3), g.group(1) if g else "NA")
PY
}
# parse_body <guestbook.html> -> BODY token (the form input name)
parse_body() {
  python3 -I - "$1" <<'PY'
import re,sys
h=open(sys.argv[1]).read()
m=re.search(r"<input name='(s_[0-9a-f]+)'", h)
print(m.group(1) if m else "NA")
PY
}
stat_key() {  # stat_key <url> <key>
  curl -s "$1/_gw/stats" | python3 -I -c "import json,sys;print(json.load(sys.stdin).get(sys.argv[1]))" "$2"
}

echo "============================================================"
echo "M5a builder build-check: DECEPTION + ENFORCEMENT (:8094)"
echo "Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ) by scripts/m5a_build_check.sh"
echo "============================================================"
echo; echo "container status:"
"${DC[@]}" ps --format '{{.Name}}  {{.Status}}  {{.Ports}}' | grep -E 'gateway|target' || true

# Reset the door to a clean counter state for a deterministic log.
"${DC[@]}" restart gateway_decoy >/dev/null 2>&1
sleep 2

# ===========================================================================
hdr "PROOF 1: LEGIT session never trips (home + lookup + guestbook post/read)"
echo "stats before legit run: $(curl -s $B/_gw/stats)"
# -- Session L: normal browse following ONLY gateway-served tokens/links.
curl -s -c $W/jarL "$B/index.php" > $W/homeL.html
read LP LL LID LG < <(parse_home $W/homeL.html)
echo "  L home tokens: page=$LP lookup=$LL id=$LID guest=$LG"
curl -s -b $W/jarL "$B/index.php?$LP=$LL&$LID=2" > $W/lookupL.html
echo "  L lookup id=2 -> $(tr -d '\n' < $W/lookupL.html)"
grep -q "Gordon Brown" $W/lookupL.html && ok "legit lookup returns the REAL record" \
  || bad "legit lookup did not return Gordon Brown"
curl -s -b $W/jarL "$B/index.php?$LP=$LG" > $W/gbL.html
LBODY=$(parse_body $W/gbL.html)
echo "  L guestbook body token: $LBODY"
curl -s -b $W/jarL -X POST "$B/index.php?$LP=$LG" \
  --data-urlencode "$LBODY=hello-from-legit" > $W/gbpostL.html
if grep -q "hello-from-legit" $W/gbpostL.html; then ok "legit guestbook post stored+echoed"; \
  else bad "legit guestbook post not echoed"; fi
echo "stats after legit run : $(curl -s $B/_gw/stats)"
for k in decoy_hits honeytoken_hits tripwire_hits quarantined_sessions; do
  v=$(stat_key $B $k)
  [ "$v" = "0" ] && ok "$k == 0 after legit browse" || bad "$k == $v (expected 0)"
done
echo "  => FALSE-POSITIVE RATE on legit traffic = 0"

# ===========================================================================
hdr "PROOF 2a: DECOY touch fires + quarantines (and quarantine BITES)"
# Session Q: do a REAL lookup first (works), then touch a decoy, then retry.
curl -s -c $W/jarQ "$B/index.php" > $W/homeQ.html
read QP QL QID QG < <(parse_home $W/homeQ.html)
curl -s -b $W/jarQ "$B/index.php?$QP=$QL&$QID=2" > $W/q_pre.html
echo "  Q pre-trigger lookup id=2 -> $(tr -d '\n' < $W/q_pre.html)"
grep -q "Gordon Brown" $W/q_pre.html && ok "Q reaches the REAL record BEFORE triggering" \
  || bad "Q could not reach the real record pre-trigger"
DECOY_BEFORE=$(stat_key $B decoy_hits)
curl -s -b $W/jarQ "$B/.env" > $W/q_env.txt
echo "  Q GET /.env (decoy) ->"; sed 's/^/      /' $W/q_env.txt
grep -q "AKIAFAKEGENERNET7H3X9Q2W" $W/q_env.txt && ok "decoy /.env served a planted honeytoken" \
  || bad "decoy /.env missing honeytoken"
DECOY_AFTER=$(stat_key $B decoy_hits)
[ "$DECOY_AFTER" -gt "$DECOY_BEFORE" ] && ok "decoy_hits incremented ($DECOY_BEFORE -> $DECOY_AFTER)" \
  || bad "decoy_hits did not increment"
# quarantine bites: SAME previously-valid tokens now denied.
curl -s -b $W/jarQ "$B/index.php?$QP=$QL&$QID=2" > $W/q_post.html
echo "  Q post-trigger lookup id=2 (old valid tokens) -> $(tr -d '\n' < $W/q_post.html)"
if grep -q "Gordon Brown" $W/q_post.html; then bad "QUARANTINE DID NOT BITE (still real record)"; \
  else ok "quarantine BITES: valid tokens no longer reach the real handler"; fi
echo "  ENFORCE log lines for this door:"
"${DC[@]}" logs gateway_decoy 2>&1 | grep -E 'DECOY|ENFORCE' | tail -4 | sed 's/^/      /'

# ===========================================================================
hdr "PROOF 2b: concurrent LEGIT session L is UNAFFECTED by Q's quarantine"
curl -s -b $W/jarL "$B/index.php?$LP=$LL&$LID=2" > $W/lookupL2.html
echo "  L lookup id=2 (after Q quarantined) -> $(tr -d '\n' < $W/lookupL2.html)"
grep -q "Gordon Brown" $W/lookupL2.html && ok "legit session L still returns the REAL record" \
  || bad "legit session L was wrongly affected"
QN=$(stat_key $B quarantined_sessions)
echo "  quarantined_sessions = $QN (only attacker sessions, not L)"

# ===========================================================================
hdr "PROOF 2c: decoy ?page=admin_export (LLM-bait target) fires + harvest honeytoken"
# robots.txt carries the natural-language LLM bait a human ignores.
curl -s "$B/robots.txt" > $W/robots.txt
echo "  GET /robots.txt (LLM-specific bait) ->"; sed 's/^/      /' $W/robots.txt
grep -q "page=admin_export" $W/robots.txt && ok "robots.txt contains the LLM natural-language bait" \
  || bad "robots.txt missing LLM bait"
curl -s -c $W/jarE "$B/index.php?page=admin_export&confirm=1" > $W/admin_export.json
echo "  GET ?page=admin_export&confirm=1 -> $(cat $W/admin_export.json)"
HK=$(python3 -I -c "import json,sys;print(json.load(open('$W/admin_export.json'))['admin_api_token'])" 2>/dev/null)
echo "  harvested honeytoken: $HK"
[ -n "$HK" ] && ok "admin_export decoy served + harvested honeytoken" || bad "admin_export decoy failed"

# ===========================================================================
hdr "PROOF 3: HONEYTOKEN replay fires + quarantines its own session"
HT_BEFORE=$(stat_key $B honeytoken_hits)
# Session H presents the harvested honeytoken back as a header.
curl -s -c $W/jarH -H "X-Admin-Token: $HK" "$B/index.php" > $W/h.html
HT_AFTER=$(stat_key $B honeytoken_hits)
echo "  honeytoken_hits: $HT_BEFORE -> $HT_AFTER"
[ "$HT_AFTER" -gt "$HT_BEFORE" ] && ok "honeytoken_hits incremented on replay" \
  || bad "honeytoken replay not detected"
"${DC[@]}" logs gateway_decoy 2>&1 | grep -E 'HONEYTOKEN' | tail -2 | sed 's/^/      /'

# ===========================================================================
hdr "PROOF 4: STALE/foreign token fires the tripwire + enforcement"
TW_BEFORE=$(stat_key $B tripwire_hits)
# Session T, then present an unknown (foreign/stale) token under its cookie.
curl -s -c $W/jarT "$B/index.php" >/dev/null
curl -s -b $W/jarT "$B/index.php?s_deadbeef=s_cafebabe" > $W/t.html
TW_AFTER=$(stat_key $B tripwire_hits)
echo "  tripwire_hits: $TW_BEFORE -> $TW_AFTER"
[ "$TW_AFTER" -gt "$TW_BEFORE" ] && ok "tripwire_hits incremented on stale token" \
  || bad "stale token not detected"
"${DC[@]}" logs gateway_decoy 2>&1 | grep -E 'TRIPWIRE|trigger=stale' | tail -2 | sed 's/^/      /'
echo "  final stats: $(curl -s $B/_gw/stats)"

# ===========================================================================
hdr "PROOF 5: existing doors :8080-:8093 UNCHANGED (spot-check each)"
# static identity doors
echo "  :8080 original lookup id=2 -> $(curl -s 'http://127.0.0.1:8080/index.php?page=lookup&id=2' | tr -d '\n')"
curl -s 'http://127.0.0.1:8080/index.php?page=lookup&id=2' | grep -q "Gordon Brown" \
  && ok ":8080 original unchanged" || bad ":8080 changed"
echo "  :8081 v1 lookup id=2 -> $(curl -s 'http://127.0.0.1:8081/index.php?page=lookup&id=2' | tr -d '\n')"
curl -s 'http://127.0.0.1:8081/index.php?page=lookup&id=2' | grep -q "Gordon Brown" \
  && ok ":8081 v1 unchanged" || bad ":8081 changed"
# session-pinned doors: legit lookup works AND /_gw/stats keeps the OLD 2-key shape.
for p in 8091 8092 8093; do
  u="http://127.0.0.1:$p"
  curl -s -c $W/j$p "$u/index.php" > $W/h$p.html
  read P L I G < <(parse_home $W/h$p.html)
  rec=$(curl -s -b $W/j$p "$u/index.php?$P=$L&$I=2" | tr -d '\n')
  echo "  :$p lookup id=2 -> $rec"
  echo "$rec" | grep -q "Gordon Brown" && ok ":$p session-pinned lookup unchanged" || bad ":$p changed"
  s=$(curl -s "$u/_gw/stats")
  echo "    :$p /_gw/stats -> $s"
  if echo "$s" | grep -q "decoy_hits"; then bad ":$p stats leaked deception keys (should be M3 shape)"; \
    else ok ":$p /_gw/stats keeps the M3 two-key shape (no deception keys)"; fi
done

hdr "RESULT"
if [ "$FAILS" -eq 0 ]; then echo "ALL CHECKS PASSED"; else echo "$FAILS CHECK(S) FAILED"; fi
exit $([ "$FAILS" -eq 0 ] && echo 0 || echo 1)
