# shellcheck shell=bash disable=SC2034,SC2154

agent_approval_bypass() {
    agent_bypass_args=()
    if ((${#args[@]})); then
        case "${args[0]}" in
            -h|--help|-v|--version|--setup|--check-upgrade|help|mcp|config|logout|update) return 0 ;;
        esac
    fi
    agent_bypass_args=(--auto-approve)
}
