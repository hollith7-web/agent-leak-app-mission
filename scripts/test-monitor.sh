#!/usr/bin/env bash
# Run as an ordinary user in a Linux sandbox.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
[[ $EUID != 0 ]] || exit 2
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for arg in 0 -1 bad; do
    if bash "$here/monitor.sh" $$ "$arg" > /dev/null; then exit 1; fi
done
if bash "$here/monitor.sh" 99999999 >/dev/null; then exit 1; fi
echo "PASS PID and interval validation"
bash "$here/test-alerts.sh"
cat > "$tmp/tree" <<'END'
#!/bin/bash
sleep 4 &
bash -c 'sleep 3 & wait' &
wait
END
chmod 700 "$tmp/tree"
"$tmp/tree" &
leader=$!
bash "$here/monitor.sh" "$leader" 0.1 > "$tmp/tree.csv"
wait "$leader"
awk -F, -v root="$leader" '
NR>1 {
    if (NF!=13 || $12<=0 || $13<$8) exit 1
    if ($5==root) children[$4]=1
    if ($5 in children) grandchild=1
}
END {if (length(children)!=2 || !grandchild) exit 1}
' "$tmp/tree.csv"
echo "PASS two children, grandchild, start_ticks and VSZ"
rc=0
MONITOR_INTERVAL=bad bash "$here/run-case.sh" "$tmp/tree" "$tmp/broken" 50 40 false 8 || rc=$?
[[ $rc == 3 && $(<"$tmp/broken/run.txt") == *MONITOR_ERROR=* ]]
echo "PASS observer failure propagated"
"${PYTHON:-python3}" -c '
import time
blocks = []
for i in range(14):
    time.sleep(0.2)
    blocks.append(bytearray(1024 * 1024))
time.sleep(1)
' &
target=$!
ALERT_SAMPLES=2 ALERT_GROWTH_KIB_S=100 bash "$here/monitor.sh" "$target" 0.32 > "$tmp/growth.csv" 2>"$tmp/events"
wait "$target"
cat "$tmp/events"
[[ $(<"$tmp/events") == *"FIRING pid=$target metric=rss_growth_kib_s"* ]]
[[ $(<"$tmp/events") == *"RESOLVED pid=$target metric=rss_growth_kib_s"* ]]
echo "PASS real memory growth and recovery"
