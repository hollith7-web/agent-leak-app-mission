#!/bin/bash
set -eu
umask 077
[[ $EUID != 0 && $# == 2 && -x $1 ]] || { echo "Usage (non-root): bash test-boot.sh BINARY NEW_DIR" >&2; exit 2; }
binary=$(realpath "$1")
export LC_ALL=C TZ=KST-9 SHELL=/bin/bash
base=$(realpath -m "$2")
mkdir -- "$base"
for name in no-home wrong-port no-upload no-key-dir wrong-key no-log-write low-mem high-cpu bad-bool yes no 1 0; do
    (
        export AGENT_HOME="$base/$name/home" AGENT_PORT=15034 MEMORY_LIMIT=512 CPU_MAX_OCCUPY=40 MULTI_THREAD_ENABLE=false
        export AGENT_UPLOAD_DIR="$AGENT_HOME/upload_files" AGENT_KEY_PATH="$AGENT_HOME/api_keys" AGENT_LOG_DIR="$AGENT_HOME/logs"
        mkdir -p "$AGENT_UPLOAD_DIR" "$AGENT_KEY_PATH" "$AGENT_LOG_DIR"
        printf %s agent_api_key_test > "$AGENT_KEY_PATH/secret.key"
        chmod 600 "$AGENT_KEY_PATH/secret.key"
        case "$name" in
            no-home) unset AGENT_HOME ;;
            wrong-port) export AGENT_PORT=15035 ;;
            no-upload) rmdir "$AGENT_UPLOAD_DIR" ;;
            no-key-dir) rm "$AGENT_KEY_PATH/secret.key"; rmdir "$AGENT_KEY_PATH" ;;
            wrong-key) printf %s incorrect > "$AGENT_KEY_PATH/secret.key" ;;
            no-log-write) chmod 500 "$AGENT_LOG_DIR" ;;
            low-mem) export MEMORY_LIMIT=49 ;;
            high-cpu) export CPU_MAX_OCCUPY=101 ;;
            bad-bool) export MULTI_THREAD_ENABLE=maybe ;;
            *) export MULTI_THREAD_ENABLE="$name" ;;
        esac
        rc=0
        timeout -k 2 15 "$binary" || rc=$?
        printf '\nWAIT_STATUS=%s\n' "$rc"
    ) > "$base/$name.log" 2>&1
done
"${PYTHON:-python3}" "$(dirname "$0")/verify-evidence.py" --boot-only "$base"
