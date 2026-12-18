# Sourced by monitor.sh. Thresholds apply independently to each PID/start time.
init_alerts() {
    declare -gA alert_count=() alert_active=()
    local name
    for name in ALERT_RSS_KIB ALERT_CPU_PCT ALERT_GROWTH_KIB_S ALERT_SAMPLES; do
        local value=${!name-}
        [[ -z $value || $value =~ ^[1-9][0-9]{0,8}$ ]] || {
            printf 'Invalid %s (expected a positive integer)\n' "$name" >&2
            return 2
        }
    done
    if [[ -n ${ALERT_WEBHOOK_URL:-} ]]; then
        [[ $ALERT_WEBHOOK_URL == https://* || $ALERT_WEBHOOK_URL == http://127.0.0.1:* ]] &&
            command -v curl >/dev/null || { echo 'Webhook requires HTTPS (or loopback HTTP) and curl' >&2; return 2; }
    fi
}

observe_metric() {
    local process=$1 metric=$2 value=$3 threshold=$4 breached=$5 stamp=$6
    local id=$process/$metric state
    if ((breached)); then
        alert_count[$id]=$(( ${alert_count[$id]:-0} + 1 ))
        ((alert_count[$id] >= ${ALERT_SAMPLES:-3})) || return 0
        [[ ${alert_active[$id]:-0} == 0 ]] || return 0
        alert_active[$id]=1
        state=FIRING
    else
        alert_count[$id]=0
        [[ ${alert_active[$id]:-0} == 1 ]] || return 0
        alert_active[$id]=0
        state=RESOLVED
    fi
    local event
    printf -v event '%s %s pid=%s metric=%s value=%s threshold=%s start_ticks=%s' "$stamp" "$state" "${process%%:*}" "$metric" "$value" "$threshold" "${process#*:}"
    printf '%s\n' "$event" >&2
    if [[ -n ${ALERT_WEBHOOK_URL:-} ]]; then
        curl --silent --fail --output /dev/null --max-time 2 -H 'Content-Type: application/json' \
            --data-binary "{\"text\":\"$event\"}" "$ALERT_WEBHOOK_URL" ||
            printf 'WEBHOOK_FAILED pid=%s metric=%s\n' "${process%%:*}" "$metric" >&2
    fi
}
