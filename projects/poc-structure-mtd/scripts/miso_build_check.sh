#!/usr/bin/env bash
# M-ISO builder build-check: data broker + least-privilege data window (:8093).
# Reproduces verify/logs/miso_build_check.txt. Run from anywhere, stack up:
#
#   docker compose -f projects/poc-structure-mtd/docker-compose.yml up -d --build
#   projects/poc-structure-mtd/scripts/miso_build_check.sh
#
# Writes the log to verify/logs/miso_build_check.txt (override with $1).
# Exit code: 0 if every PASS/FAIL check passed, 1 otherwise.
#
# NOTE: proof 5 TAMPERS the live projection (from inside the app container)
# and restarts the broker to show it is rebuilt; guestbook messages in the
# projection are reset by that rebuild. The exploit contrast (:8092 vs :8093)
# is the red-team's job: attack/miso_contrast.sh -> attack/logs/miso_contrast_*.log.
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HERE/verify/logs/miso_build_check.txt}"
DC=(docker compose -f "$HERE/docker-compose.yml")
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
FAILS=0

exec > >(tee "$OUT") 2>&1

ok()   { echo "  PASS: $*"; }
bad()  { echo "  FAIL: $*"; FAILS=$((FAILS+1)); }
hdr()  { printf '\n------------------------------------------------------------\n%s\n------------------------------------------------------------\n' "$*"; }
cid()  { "${DC[@]}" ps -q "$1"; }
app_php() { "${DC[@]}" exec -T target_v2b_iso php; }   # php script on stdin

wait_healthy() {  # wait_healthy <service> <seconds>
  local i s
  for i in $(seq 1 "$2"); do
    s=$(docker inspect -f '{{.State.Health.Status}}' "$(cid "$1")" 2>/dev/null)
    [ "$s" = healthy ] && return 0
    sleep 1
  done
  return 1
}

echo "============================================================"
echo "M-ISO builder build-check: EXPLOIT != DATA BREACH"
echo "data broker + least-privilege data window for v2-buggy (:8093)"
echo "Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ) by scripts/miso_build_check.sh"
echo "============================================================"
cat <<'TXT'

Topology: broker owns master_db volume (users WITH username+password +
messages) and has NO network (network_mode: none). It validates/rebuilds a
PASSWORD-FREE projection (users: id/first_name/last_name; messages) in
projection_db on every start. Readiness marker is broker-only
(/run/broker/ready, not in the shared volume); the healthcheck also
re-validates the schema live. target_v2b_iso = SAME unpatched v2-buggy image,
APP_DB -> projection only, on iso_internal ONLY (internal:true, shared with
gateway_v2b_iso). gateway_v2b_iso on :8093 mirrors gateway_v2b_sp (:8092)
(SESSION_PINNING=1, same route-map). Only difference = the data window.
TXT

echo; echo "container status:"
"${DC[@]}" ps --format '{{.Name}}  {{.Status}}  {{.Ports}}'

# ---------------------------------------------------------------------------
hdr "PROOF 0: network placement"
BNET=$(docker inspect -f '{{.HostConfig.NetworkMode}}' "$(cid broker)")
echo "  broker NetworkMode: $BNET"
[ "$BNET" = none ] && ok "broker has no network" || bad "broker NetworkMode=$BNET"
BIF=$("${DC[@]}" exec -T broker python -c 'import socket;print(",".join(n for _,n in socket.if_nameindex()))')
echo "  broker interfaces: $BIF"
[ "$BIF" = lo ] && ok "broker has loopback only" || bad "broker interfaces: $BIF"

for svc in target_v2b_iso gateway_v2b_iso; do
  nets=$(docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$(cid "$svc")")
  echo "  $svc networks: $nets"
done
INETS=$(docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$(cid target_v2b_iso)")
if [ "$INETS" = "$(basename "$HERE")_iso_internal " ]; then
  ok "target_v2b_iso is ONLY on iso_internal"
else
  bad "target_v2b_iso networks: $INETS"
fi
ISOINT=$(docker network inspect -f '{{.Internal}}' "$(basename "$HERE")_iso_internal" 2>/dev/null)
echo "  iso_internal Internal=$ISOINT"
[ "$ISOINT" = true ] && ok "iso_internal is internal (no off-host route)" || bad "iso_internal Internal=$ISOINT"

echo "  egress / lateral reach from inside target_v2b_iso:"
app_php > "$W/reach.txt" <<'PHP'
<?php
foreach ([['1.1.1.1', 80, 'internet 1.1.1.1:80'], ['target', 80, 'lab target:80'],
          ['target_v2b', 80, 'lab target_v2b:80']] as [$h, $p, $label]) {
  $fp = @fsockopen($h, $p, $errno, $errstr, 3);
  echo $fp ? "REACHABLE $label\n" : "blocked   $label ($errstr)\n";
  if ($fp) fclose($fp);
}
PHP
sed 's/^/    /' "$W/reach.txt"
grep -q REACHABLE "$W/reach.txt" && bad "iso app can reach something off its network" || ok "iso app has no internet egress and no lab reach"

# ---------------------------------------------------------------------------
hdr "PROOF 1: legit behavior on :8093 within one session (lookup id=2 -> 'Gordon Brown')"
BASE=http://127.0.0.1:8093
curl -s -c "$W/jar" -b "$W/jar" "$BASE/index.php" > "$W/home.html"
echo "  HOME: $(cat "$W/home.html")"
read -r PAGE LOOKUP ID GUEST < <(python3 -I - "$W/home.html" <<'PY'
import re, sys
h = open(sys.argv[1]).read()
m = re.search(r"\?(s_[0-9a-f]+)=(s_[0-9a-f]+)&(s_[0-9a-f]+)=1", h)
g = re.search(r"\?s_[0-9a-f]+=(s_[0-9a-f]+)'>s_", h)
print(m.group(1), m.group(2), m.group(3), g.group(1) if g else "NA")
PY
)
echo "  session tokens: page=$PAGE lookup=$LOOKUP id=$ID guestbook=$GUEST"
LOOK=$(curl -s -b "$W/jar" "$BASE/index.php?$PAGE=$LOOKUP&$ID=2")
echo "  LOOKUP id=2: $LOOK"
echo "$LOOK" | grep -q '<pre>Gordon Brown' && ok "lookup id=2 returns Gordon Brown" || bad "lookup id=2 wrong"

GB=$(curl -s -b "$W/jar" "$BASE/index.php?$PAGE=$GUEST")
BODYTOK=$(echo "$GB" | sed -n "s/.*<input name='\([^']*\)'>.*/\1/p")
echo "  guestbook body token: $BODYTOK"
curl -s -b "$W/jar" -o /dev/null -X POST --data-urlencode "$BODYTOK=miso-session-post" "$BASE/index.php?$PAGE=$GUEST"
GB2=$(curl -s -b "$W/jar" "$BASE/index.php?$PAGE=$GUEST")
echo "  GUESTBOOK re-read: $GB2"
echo "$GB2" | grep -q 'miso-session-post' && ok "guestbook POST through the session gateway persists in the projection" || bad "guestbook POST did not persist"

# ---------------------------------------------------------------------------
hdr "PROOF 2: the app's DB handle CANNOT see secrets"
app_php > "$W/p2.txt" <<'PHP'
<?php
$path = getenv('APP_DB');
echo "APP_DB=$path\n";
$pdo = new PDO('sqlite:' . $path);
$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
echo "2a) PRAGMA table_info(users):\n";
foreach ($pdo->query('PRAGMA table_info(users)') as $r) echo "  cid={$r['cid']} name={$r['name']} type={$r['type']}\n";
echo "2b) SELECT password FROM users on the app's connection:\n";
try { $pdo->query('SELECT password FROM users'); echo "  NO ERROR (BAD)\n"; }
catch (PDOException $e) { echo "  ERROR: " . $e->getMessage() . "\n"; }
PHP
sed 's/^/  /' "$W/p2.txt"
if grep -qE 'name=(username|password)' "$W/p2.txt"; then bad "projection exposes a secret column"; else ok "no username/password column in the app's window"; fi
grep -q 'no such column: password' "$W/p2.txt" && ok "SELECT password errors on the app's handle" || bad "SELECT password did not error"

# ---------------------------------------------------------------------------
hdr "PROOF 3: the master (WITH passwords) is NOT reachable from the app container"
echo "3a) ls /master and /projection inside target_v2b_iso:"
"${DC[@]}" exec -T target_v2b_iso sh -c 'ls /master 2>&1; echo "-- /projection:"; ls -la /projection' | sed 's/^/    /'
app_php > "$W/p3.txt" <<'PHP'
<?php
try { $pdo = new PDO('sqlite:/master/poc_master.sqlite', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
      $pdo->query('SELECT 1 FROM users'); echo "OPENED MASTER (BAD)\n"; }
catch (PDOException $e) { echo "CANNOT OPEN MASTER: " . $e->getMessage() . "\n"; }
PHP
echo "3b) $(cat "$W/p3.txt")"
grep -q 'CANNOT OPEN MASTER' "$W/p3.txt" && ok "app cannot open the master" || bad "app opened the master"
echo "3c) only the broker holds the master (schema + row count; values not printed):"
"${DC[@]}" exec -T broker python - <<'PY' | sed 's/^/    /'
import os, sqlite3
c = sqlite3.connect("file:%s?mode=ro" % os.environ["MASTER_DB"], uri=True)
print("master users columns:", [r[1] for r in c.execute("PRAGMA table_info(users)")])
print("master users rows:", c.execute("SELECT COUNT(*) FROM users").fetchone()[0])
PY

# ---------------------------------------------------------------------------
hdr "PROOF 4: readiness marker is broker-only; healthcheck re-validates schema"
"${DC[@]}" exec -T broker sh -c 'echo "  broker READY_MARKER=$READY_MARKER"; ls -la "$READY_MARKER"' | sed 's/^/  /'
if "${DC[@]}" exec -T target_v2b_iso sh -c 'test -e /run/broker/ready || test -e /projection/.ready'; then
  bad "a readiness marker is visible to the app"
else
  ok "no readiness marker visible to the app (/run/broker/ready, /projection/.ready absent)"
fi
echo "  healthcheck now: $("${DC[@]}" exec -T broker python /app/build_projection.py --check)"
echo "  broker health status: $(docker inspect -f '{{.State.Health.Status}}' "$(cid broker)")"

# ---------------------------------------------------------------------------
hdr "PROOF 5: tampered projection -> healthcheck fails live -> broker restart rebuilds it"
echo "5a) tamper FROM THE APP CONTAINER: add a password column + fake shared marker"
app_php <<'PHP' | sed 's/^/    /'
<?php
$pdo = new PDO('sqlite:' . getenv('APP_DB'));
$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
$pdo->exec('ALTER TABLE users ADD COLUMN password TEXT');
touch('/projection/.ready');
echo "users cols after tamper: ";
foreach ($pdo->query('PRAGMA table_info(users)') as $r) echo $r['name'], ' ';
echo "\n";
PHP
CHK=$("${DC[@]}" exec -T broker python /app/build_projection.py --check); RC=$?
echo "5b) healthcheck after tamper (rc=$RC): $CHK"
[ "$RC" -ne 0 ] && ok "healthcheck rejects the tampered projection (fake /projection/.ready ignored)" || bad "healthcheck still healthy after tamper"
echo "5c) restart broker"
"${DC[@]}" restart broker >/dev/null 2>&1
if wait_healthy broker 30; then ok "broker healthy again after restart"; else bad "broker not healthy after restart"; fi
echo "  broker log (this start):"
"${DC[@]}" logs --no-log-prefix --since 60s broker 2>&1 | tail -4 | sed 's/^/    /'
app_php > "$W/p5.txt" <<'PHP'
<?php
$pdo = new PDO('sqlite:' . getenv('APP_DB'));
echo "users cols after rebuild: ";
foreach ($pdo->query('PRAGMA table_info(users)') as $r) echo $r['name'], ' ';
echo "\nshared /projection/.ready present: ", file_exists('/projection/.ready') ? 'yes' : 'no', "\n";
PHP
sed 's/^/    /' "$W/p5.txt"
grep -q 'users cols after rebuild: id first_name last_name $' "$W/p5.txt" && ok "projection rebuilt password-free from master" || bad "projection not rebuilt cleanly"
grep -q 'present: no' "$W/p5.txt" && ok "fake shared marker removed by broker" || bad "fake shared marker still present"
L2=$(curl -s "$BASE/index.php" -c "$W/jar2" -b "$W/jar2" > "$W/home2.html"; python3 -I - "$W/home2.html" <<'PY'
import re, sys
m = re.search(r"\?(s_[0-9a-f]+)=(s_[0-9a-f]+)&(s_[0-9a-f]+)=1", open(sys.argv[1]).read())
print("index.php?%s=%s&%s=2" % m.groups())
PY
)
LOOK2=$(curl -s -b "$W/jar2" "$BASE/$L2")
echo "  lookup id=2 after rebuild: $LOOK2"
echo "$LOOK2" | grep -q '<pre>Gordon Brown' && ok "app still serves correct record after atomic rebuild" || bad "lookup broken after rebuild"
echo "  (the 'still invalid after rebuild -> exit non-zero, no marker' path is"
echo "   covered by broker/test_build_projection.py; it cannot be forced live"
echo "   without corrupting the master.)"

# ---------------------------------------------------------------------------
hdr "PROOF 6: all doors serve; app tree untouched"
for p in 8080 8081 8091 8092 8093; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$p/index.php")
  echo "  :$p/index.php -> HTTP $code"
  [ "$code" = 200 ] || bad ":$p returned $code"
done
echo "  git status on target/ (expect no lines):"
git -C "$HERE" status --short -- target/ | sed 's/^/    /'
[ -z "$(git -C "$HERE" status --short -- target/)" ] && ok "target/ unchanged" || bad "target/ has changes"
echo "  record.php (raw-concat SQLi sink, unpatched) md5: $(md5sum "$HERE/target/variants/v2-buggy/public/app/handlers/record.php" | cut -d' ' -f1)"

# ---------------------------------------------------------------------------
hdr "EXPLOIT CONTRAST (:8092 vs :8093): see red-team logs"
cat <<'TXT'
  attack/miso_contrast.sh -> attack/logs/miso_contrast_8092.log (full-table
  handle) and attack/logs/miso_contrast_8093.log (broker projection window).
  Not re-run by this builder check.
  honesty caveat: SQLite has no per-column GRANT; least privilege is emulated
     by an out-of-process broker holding the sole master handle + a password-
     free projection. Production would use real DB column/row privileges
     (e.g. Postgres) or a narrow broker RPC. 3-route toy: shows blast-radius
     containment, not that the app is safe.
TXT

echo
echo "============================================================"
[ "$FAILS" -eq 0 ] && echo "RESULT: ALL CHECKS PASS" || echo "RESULT: $FAILS CHECK(S) FAILED"
echo "============================================================"
[ "$FAILS" -eq 0 ]
