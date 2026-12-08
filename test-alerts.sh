#!/usr/bin/env bash
# Deterministic threshold transitions. Run with Bash from any directory.
set -eu
source "$(dirname -- "${BASH_SOURCE[0]}")/alerts.sh"
ALERT_SAMPLES=2
init_alerts
out=$(mktemp)
trap 'rm -f "$out"' EXIT
for observation in 9 10 9 10 11 12 8 8 10 10; do
    observe_metric 42:123 rss_kib "$observation" 10 "$((observation >= 10))" fixture
done 2>"$out"
cat "$out"
[[ $(awk '{print $2}' "$out" | paste -sd,) == FIRING,RESOLVED,FIRING ]]
