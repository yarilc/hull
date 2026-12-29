# shellcheck shell=bash disable=SC2034,SC2154

# Every Codex launch runs embedded with --no-daemon: a background server serves
# nothing in a container that ends with the session, and in restricted modes
# the guard also denies the server's Unix listener. Codex's own sandbox cannot
# start under the guard (Bubblewrap needs Netlink), so the sandbox override is
# restricted-only; a later operator --sandbox or -c sandbox_mode remains an
# explicit choice. Provider overrides are provider-only; -c takes precedence
# over the agent-writable config.toml.
agent_command_args() {
    agent_mode_args=(--no-daemon)
    ((restricted)) || return 0
    agent_mode_args+=(-c 'sandbox_mode="danger-full-access"')
    [[ "$1" == provider ]] || return 0
    agent_mode_args+=(-c check_for_update_on_startup=false -c analytics.enabled=false
        -c feedback.enabled=false -c 'otel.exporter="none"' -c 'otel.trace_exporter="none"'
        -c 'otel.metrics_exporter="none"' -c features.apps=false -c features.plugins=false
        -c features.remote_plugin=false -c features.plugin_discovery_prefetch=false)
}

# HULL_JADE_YOLO: Codex's own approval bypass; the core skips it in shell mode.
agent_approval_bypass() {
    agent_bypass_args=(--yolo)
}
