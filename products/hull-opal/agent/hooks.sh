# shellcheck shell=bash disable=SC2034,SC2154

# Rovo Dev's --yolo belongs to `run`, not to the `rovodev` parent command. The
# core places bypass arguments immediately after the command prefix, so the
# approval hook selects the flag only for a bare session or an explicit leading
# `run`; the command hook supplies that prefix and consumes the explicit `run`.
rovodev_yolo_run=0

agent_approval_bypass() {
    if ((${#args[@]} == 0)) || [[ ${args[0]} == run ]]; then
        rovodev_yolo_run=1
        agent_bypass_args=(--yolo)
    fi
}

# Every application invocation follows the protected acli rovodev prefix;
# shell mode never calls this hook.
agent_command_args() {
    local prefix=(rovodev)
    if ((rovodev_yolo_run)); then
        prefix+=(run)
        if ((${#args[@]})) && [[ ${args[0]} == run ]]; then
            args=("${args[@]:1}")
        fi
    fi
    agent_mode_args=("${prefix[@]}")
}
