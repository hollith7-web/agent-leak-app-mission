#!/usr/bin/env bash
set -euo pipefail
export TZ=${TZ:-KST-9}

if (( $# != 2 )) || (( EUID == 0 )); then
    printf 'Usage as a regular Linux user: %s EXECUTABLE NEW_RESULT_DIRECTORY\n' "$0" >&2
    exit 2
fi

binary=$(realpath "$1")
results=$(realpath -m "$2")
[[ -x $binary && ! -e $results ]] || {
    printf 'The binary must be executable and the result directory must be new.\n' >&2
    exit 2
}
mkdir -p "$results"
runner="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/run-case.sh"

bash "$runner" "$binary" "$results/oom-before" 50 40 false 55
bash "$runner" "$binary" "$results/oom-after" 200 40 false 48
bash "$runner" "$binary" "$results/cpu-before" 512 100 false 46
bash "$runner" "$binary" "$results/cpu-after" 512 40 false 46
bash "$runner" "$binary" "$results/deadlock-before" 512 40 true 32
bash "$runner" "$binary" "$results/deadlock-after" 512 40 false 32
