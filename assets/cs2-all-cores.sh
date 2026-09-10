#!/usr/bin/env bash
set -u

readonly CS2_APP_ID=730
readonly CS2_CPUSET=0-23
readonly CS2_PROCESS_NAME=cs2
readonly CS2_POLL_SECONDS=2

build_steam_launch_command() {
    local output_name=$1 steam_client=$2
    local -n output_ref="$output_name"
    output_ref=("$steam_client" -applaunch "$CS2_APP_ID")
}

all_threads_match_cpuset() {
    local process_id=$1 expected_cpuset=$2 status_file actual_cpuset found=no
    [[ "$process_id" =~ ^[1-9][0-9]*$ ]] || return 1
    [[ -d "/proc/$process_id/task" ]] || return 1

    for status_file in /proc/"$process_id"/task/*/status; do
        [[ -r "$status_file" ]] || continue
        found=yes
        actual_cpuset=$(awk '/^Cpus_allowed_list:/{print $2}' "$status_file")
        [[ "$actual_cpuset" == "$expected_cpuset" ]] || return 1
    done
    [[ "$found" == yes ]]
}

enforce_cpuset() {
    local process_id=$1 expected_cpuset=$2
    [[ "$process_id" =~ ^[1-9][0-9]*$ ]] || return 1
    [[ -d "/proc/$process_id/task" ]] || return 1
    taskset --all-tasks --pid --cpu-list "$expected_cpuset" "$process_id" >/dev/null || return 1
    all_threads_match_cpuset "$process_id" "$expected_cpuset"
}

notify_user() {
    command -v notify-send >/dev/null 2>&1 || return 0
    notify-send --app-name='CS2 All Cores' "$@" >/dev/null 2>&1 || true
}

main() {
    local runtime_dir state_dir log_file lock_file cs2_pid= launch_command=() attempt current_sets
    runtime_dir="${XDG_RUNTIME_DIR:-/run/user/$UID}/cs2-all-cores"
    state_dir="${XDG_STATE_HOME:-$HOME/.local/state}/cs2-all-cores"
    log_file="$state_dir/affinity.log"
    lock_file="$runtime_dir/launcher.lock"
    mkdir -p "$runtime_dir" "$state_dir"

    exec 9>"$lock_file"
    if ! flock -n 9; then
        notify_user 'Counter-Strike 2' 'All-cores controller is already active.'
        return 0
    fi

    cs2_pid=$(pgrep -n -x "$CS2_PROCESS_NAME" || true)
    if [[ -z "$cs2_pid" ]]; then
        [[ -x /usr/bin/steam ]] || {
            notify_user 'Counter-Strike 2' 'Steam executable was not found.'
            return 1
        }
        build_steam_launch_command launch_command /usr/bin/steam
        printf '%s launch=%q\n' "$(date --iso-8601=seconds)" "${launch_command[*]}" >> "$log_file"
        "${launch_command[@]}" >> "$log_file" 2>&1 &

        for attempt in $(seq 1 180); do
            cs2_pid=$(pgrep -n -x "$CS2_PROCESS_NAME" || true)
            [[ -n "$cs2_pid" ]] && break
            sleep 0.5
        done
    fi

    if [[ -z "$cs2_pid" ]]; then
        printf '%s error=cs2-start-timeout\n' "$(date --iso-8601=seconds)" >> "$log_file"
        notify_user 'Counter-Strike 2' 'Timed out waiting for the game process.'
        return 2
    fi

    printf '%s attach_pid=%s target_cpuset=%s\n' \
        "$(date --iso-8601=seconds)" "$cs2_pid" "$CS2_CPUSET" >> "$log_file"

    while kill -0 "$cs2_pid" 2>/dev/null; do
        if ! all_threads_match_cpuset "$cs2_pid" "$CS2_CPUSET"; then
            current_sets=$(awk '/^Cpus_allowed_list:/{print $2}' \
                /proc/"$cs2_pid"/task/*/status 2>/dev/null | sort -u | paste -sd ';' -)
            if enforce_cpuset "$cs2_pid" "$CS2_CPUSET"; then
                printf '%s pid=%s reapplied_from=%s target=%s\n' \
                    "$(date --iso-8601=seconds)" "$cs2_pid" "${current_sets:-unknown}" "$CS2_CPUSET" >> "$log_file"
            else
                printf '%s pid=%s apply_failed previous=%s\n' \
                    "$(date --iso-8601=seconds)" "$cs2_pid" "${current_sets:-unknown}" >> "$log_file"
            fi
        fi
        sleep "$CS2_POLL_SECONDS"
    done

    printf '%s detached_pid=%s\n' "$(date --iso-8601=seconds)" "$cs2_pid" >> "$log_file"
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    main "$@"
fi
