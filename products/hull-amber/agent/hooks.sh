# shellcheck shell=bash disable=SC2034,SC2154

# HULL_AMBER_YOLO: Claude's own approval bypass; the core skips it in shell mode.
agent_approval_bypass() {
    agent_bypass_args=(--dangerously-skip-permissions)
}
