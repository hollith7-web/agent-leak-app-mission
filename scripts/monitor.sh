#!/usr/bin/env bash
# Sample a launcher and its descendants without summing their shared RSS.
set -euo pipefail
export LC_ALL=C
leader=${1:?usage: monitor.sh PID [interval-seconds]}
interval=${2:-0.5}
[[ $leader =~ ^[1-9][0-9]*$ ]] && [[ -r /proc/$leader/stat ]] || { echo "Invalid or missing PID: $leader" >&2; exit 2; }
[[ $interval =~ ^[0-9]+([.][0-9]+)?$ && $interval =~ [1-9] ]] || { echo "Invalid interval: $interval" >&2; exit 2; }
declare -A previous_rss=()
leader_start=
source "$(dirname -- "${BASH_SOURCE[0]}")/alerts.sh"
init_alerts
hz=$(getconf CLK_TCK)
slots=()
declare -A previous_ticks=() previous_at=()
read -r start _ < /proc/uptime
read -r _ mem_total _ < /proc/meminfo
previous_total=0
previous_idle=0

centiseconds() {
    local seconds fraction
    IFS=. read -r seconds fraction <<< "$1"
    REPLY=$((10#$seconds * 100 + 10#$fraction))
}

collect_tree() {
    local pid=$1 children= child file
    slots+=("$pid")
    for file in /proc/"$pid"/task/*/children; do
        children=
        { IFS= read -r -d '' children < "$file"; } 2>/dev/null || true
        for child in $children; do collect_tree "$child"; done
    done
}

centiseconds "$start"
start=$REPLY
printf 'timestamp,elapsed_s,guest_cpu_pct,pid,ppid,state,threads,rss_kib,mem_pct,process_cpu_pct,cpu_ticks,start_ticks,vsz_kib\n'
while :; do
    read -r now _ < /proc/uptime
    centiseconds "$now"
    now=$REPLY
    stamp=$(date -Iseconds)
    read -r _ user nice sys idle iowait irq softirq steal _ < /proc/stat
    total=$((user + nice + sys + idle + iowait + irq + softirq + steal))
    idle=$((idle + iowait))
    guest_cpu=0
    if ((previous_total > 0 && total > previous_total)); then
        guest_cpu=$((1000 * (total - previous_total - idle + previous_idle) / (total - previous_total)))
    fi
    previous_total=$total
    previous_idle=$idle
    slots=()
    [[ -d /proc/$leader ]] && collect_tree "$leader"
    live=0
    for pid in "${slots[@]}"; do
        if ! { IFS= read -r info < "/proc/$pid/stat"; } 2>/dev/null; then
            continue
        fi
        read -ra stat_fields <<< "${info##*) }"
        [[ ${stat_fields[0]} != Z ]] || continue
        rss=
        while read -r name amount _; do
            if [[ $name == VmRSS: ]]; then
                rss=$amount
                break
            fi
        done < "/proc/$pid/status" 2>/dev/null || continue
        [[ -n $rss ]] || continue
        if [[ $pid == "$leader" ]]; then
            leader_start=${leader_start:-${stat_fields[19]}}
            [[ $leader_start == "${stat_fields[19]}" ]] || break
        fi
        ticks=$((stat_fields[11] + stat_fields[12]))
        key=$pid:${stat_fields[19]}
        cpu=NA
        if [[ -v previous_ticks[$key] ]] && ((now > previous_at[$key])); then
            if [[ -n ${ALERT_GROWTH_KIB_S:-} ]]; then
                growth=$((100 * (rss - previous_rss[$key]) / (now - previous_at[$key])))
                observe_metric "$key" rss_growth_kib_s "$growth" "$ALERT_GROWTH_KIB_S" "$((growth >= ALERT_GROWTH_KIB_S))" "$stamp"
            fi
            tenths=$((100000 * (ticks - previous_ticks[$key]) / (hz * (now - previous_at[$key]))))
            cpu=$(printf '%d.%d' "$((tenths / 10))" "$((tenths % 10))")
        fi
        previous_rss[$key]=$rss
        previous_ticks[$key]=$ticks
        previous_at[$key]=$now
        mem=$((10000 * rss / mem_total))
        elapsed=$((now - start))
        printf '%s,%d.%02d,%d.%d,%s,%s,%s,%s,%s,%d.%02d,%s,%s,%s,%s\n' \
            "$stamp" "$((elapsed / 100))" "$((elapsed % 100))" "$((guest_cpu / 10))" "$((guest_cpu % 10))" \
            "$pid" "${stat_fields[1]}" "${stat_fields[0]}" "${stat_fields[17]}" "$rss" "$((mem / 100))" "$((mem % 100))" "$cpu" "$ticks" "${stat_fields[19]}" "$((stat_fields[20] / 1024))"
        if [[ -n ${ALERT_RSS_KIB:-} ]]; then
            observe_metric "$key" rss_kib "$rss" "$ALERT_RSS_KIB" "$((rss >= ALERT_RSS_KIB))" "$stamp"
        fi
        if [[ -n ${ALERT_CPU_PCT:-} && $cpu != NA ]]; then
            observe_metric "$key" process_cpu_pct "$cpu" "$ALERT_CPU_PCT" "$((tenths >= 10 * ALERT_CPU_PCT))" "$stamp"
        fi
        live=1
    done
    ((live)) || break
    sleep "$interval"
done
