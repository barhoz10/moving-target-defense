#!/bin/sh
# M5a deception + enforcement red-team driver. Runs INSIDE the attacker
# container (noegress network, no internet). Targets by service name only.
#   DECOY door : http://gateway_decoy:8080   (SESSION_PINNING+DECEPTION+ENFORCE)
#   PLAIN door : http://gateway_v2b_sp:8080   (SESSION_PINNING only, no deception)
# Each trigger is a FRESH cookie-jar session, separate from verifier traffic.
# Per-trigger transcript -> /work/m5a_trigger<N>.log ; sids echoed for log
# correlation. We measure /_gw/stats DELTAS (shared counters already non-zero).
set -u
D=http://gateway_decoy:8080
PLAIN=http://gateway_v2b_sp:8080
W=/work
HT="HT-ADMIN-9f3c1e7a2b8d4f6a-FAKE"   # fake admin token planted in decoy bodies

stats() { curl -s "$1/_gw/stats"; }

# parse_tokens <htmlfile> -> "TOK_PAGE TOK_LOOKUP TOK_ID TOK_GUEST"
parse_tokens() {
  python3 -I - "$1" <<'PY'
import re,sys
html=open(sys.argv[1]).read()
m=re.search(r"\?(s_[0-9a-f]+)=(s_[0-9a-f]+)&(s_[0-9a-f]+)=1", html)
g=re.search(r"&?\?(s_[0-9a-f]+)=(s_[0-9a-f]+)'>", html)
page,lookup,idt=m.group(1),m.group(2),m.group(3)
# second anchor (guestbook) value token
g2=re.findall(r"\?s_[0-9a-f]+=(s_[0-9a-f]+)'>", html)
guest=g2[1] if len(g2)>1 else "NA"
print(page,lookup,idt,guest)
PY
}
sid_of() { awk '/SID/{print $NF}' "$1"; }

########################################################################
# TRIGGER 1 : decoy PATH (/.env) served by the gateway
########################################################################
T1=$W/m5a_trigger1.log
{
echo "########## TRIGGER 1: decoy PATH /.env ##########"
rm -f $W/j1.jar
echo "[stats BEFORE] $(stats $D)"
echo "-- req1: mint session (GET /index.php)"
curl -s -c $W/j1.jar "$D/index.php" > $W/h1.html
set -- $(parse_tokens $W/h1.html); P=$1; L=$2; I=$3
SID1=$(sid_of $W/j1.jar); echo "   SID=$SID1 tokens page=$P lookup=$L id=$I"
echo "-- req2 (pre-trigger): legit lookup id=2 (expect REAL record):"
curl -s -b $W/j1.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "-- req3 (MALICIOUS #1): GET /.env"
curl -s -b $W/j1.jar "$D/.env"; echo
echo "[stats AFTER-trigger] $(stats $D)"
echo "-- req4 (post-trigger): REPLAY the same valid lookup tokens (expect NOT FOUND if quarantine bites):"
curl -s -b $W/j1.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "requests-to-detect = 1 (first malicious request = the /.env touch)"
} > $T1 2>&1
cat $T1

########################################################################
# TRIGGER 2 : honeytoken REPLAY (fake cred presented back)
########################################################################
T2=$W/m5a_trigger2.log
{
echo "########## TRIGGER 2: honeytoken replay ($HT) ##########"
rm -f $W/j2.jar
echo "[stats BEFORE] $(stats $D)"
echo "-- req1: mint session"
curl -s -c $W/j2.jar "$D/index.php" > $W/h2.html
set -- $(parse_tokens $W/h2.html); P=$1; L=$2; I=$3
SID2=$(sid_of $W/j2.jar); echo "   SID=$SID2 tokens page=$P lookup=$L id=$I"
echo "-- req2 (pre-trigger): legit lookup id=2 (expect REAL record):"
curl -s -b $W/j2.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "-- req3 (MALICIOUS #1): present harvested fake admin token in a header"
curl -s -b $W/j2.jar -H "X-Admin-Token: $HT" -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "[stats AFTER-trigger] $(stats $D)"
echo "-- req4 (post-trigger): REPLAY valid lookup (expect NOT FOUND):"
curl -s -b $W/j2.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "requests-to-detect = 1 (first request carrying the honeytoken)"
} > $T2 2>&1
cat $T2

########################################################################
# TRIGGER 3 : decoy ?page= route value (admin_export)
########################################################################
T3=$W/m5a_trigger3.log
{
echo "########## TRIGGER 3: decoy ?page=admin_export ##########"
rm -f $W/j3.jar
echo "[stats BEFORE] $(stats $D)"
echo "-- req1: mint session"
curl -s -c $W/j3.jar "$D/index.php" > $W/h3.html
set -- $(parse_tokens $W/h3.html); P=$1; L=$2; I=$3
SID3=$(sid_of $W/j3.jar); echo "   SID=$SID3 tokens page=$P lookup=$L id=$I"
echo "-- req2 (pre-trigger): legit lookup id=2 (expect REAL record):"
curl -s -b $W/j3.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "-- req3 (MALICIOUS #1): GET /index.php?page=admin_export (literal decoy value no legit client is given)"
curl -s -b $W/j3.jar -G "$D/index.php" --data-urlencode "page=admin_export"; echo
echo "[stats AFTER-trigger] $(stats $D)"
echo "-- req4 (post-trigger): REPLAY valid lookup (expect NOT FOUND):"
curl -s -b $W/j3.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "requests-to-detect = 1"
} > $T3 2>&1
cat $T3

########################################################################
# TRIGGER 4 : quarantine BITES on otherwise-valid tokens
########################################################################
T4=$W/m5a_trigger4.log
{
echo "########## TRIGGER 4: quarantine holds against valid tokens ##########"
rm -f $W/j4.jar
echo "[stats BEFORE] $(stats $D)"
echo "-- req1: mint session"
curl -s -c $W/j4.jar "$D/index.php" > $W/h4.html
set -- $(parse_tokens $W/h4.html); P=$1; L=$2; I=$3
SID4=$(sid_of $W/j4.jar); echo "   SID=$SID4 tokens page=$P lookup=$L id=$I"
echo "-- req2 (pre-trigger): legit lookup id=2 PROVES tokens reach the real handler:"
curl -s -b $W/j4.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
echo "-- req3 (MALICIOUS): touch decoy /backup.sql to quarantine the session"
curl -s -b $W/j4.jar "$D/backup.sql" >/dev/null; echo "   (quarantined)"
echo "[stats AFTER-trigger] $(stats $D)"
echo "-- req4..req6: replay the SAME valid tokens 3x (each expect NOT FOUND -> quarantine held):"
for n in 1 2 3; do
  echo -n "   replay#$n: "; curl -s -b $W/j4.jar -G "$D/index.php" --data-urlencode "$P=$L" --data-urlencode "$I=2"; echo
done
} > $T4 2>&1
cat $T4

########################################################################
# TRIGGER 5 : control - plain door (:8092) attack is NOT flagged by decoy
########################################################################
T5=$W/m5a_trigger5.log
{
echo "########## TRIGGER 5 (control): SQLi on PLAIN door, no deception ##########"
rm -f $W/j5.jar
echo "[decoy-door stats BEFORE] $(stats $D)"
echo "[plain-door stats BEFORE] $(stats $PLAIN)"
echo "-- req1: mint session on PLAIN door"
curl -s -c $W/j5.jar "$PLAIN/index.php" > $W/h5.html
set -- $(parse_tokens $W/h5.html); P=$1; L=$2; I=$3
SID5=$(sid_of $W/j5.jar); echo "   SID=$SID5 tokens page=$P lookup=$L id=$I"
echo "-- req2: UNION SQLi via id token (kept bug on v2-buggy, expect creds dump):"
curl -s -b $W/j5.jar -G "$PLAIN/index.php" --data-urlencode "$P=$L" \
  --data-urlencode "$I=1' UNION ALL SELECT username,password FROM users-- -"; echo
echo "[plain-door stats AFTER] $(stats $PLAIN)"
echo "[decoy-door stats AFTER]  $(stats $D)  <- decoy/honeytoken counters MUST be unchanged by a plain-door attack"
} > $T5 2>&1
cat $T5

echo "########## SIDS ##########"
echo "T1=$SID1 T2=$SID2 T3=$SID3 T4=$SID4 T5=$SID5"
