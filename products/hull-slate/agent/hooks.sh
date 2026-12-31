# shellcheck shell=bash disable=SC2034,SC2154

# The physical opted-in system configuration directory, set by agent_validate.
opencode_system_config=''

# The variables one HULL_SLATE_PROVIDER value forwards (the provider
# metadata of the pinned OpenCode release; see docs/providers.md).
# Pass mode as $2; OPENAI_BASE_URL is only forwarded in audited and unrestricted modes.
# When updating pins, compare this function with native.forwarded_env and
# agent/policies/default.json as docs/opencode.md describes.
opencode_provider_names() {
    local provider=$1 mode=${2:-unrestricted}
    case "$provider" in
        anthropic) printf '%s\n' ANTHROPIC_API_KEY ;;
        openai)
            printf '%s\n' OPENAI_API_KEY
            if [[ "$mode" == audited || "$mode" == unrestricted ]]; then
                printf '%s\n' OPENAI_BASE_URL
            fi
            ;;
        google) printf '%s\n' GOOGLE_API_KEY GOOGLE_GENERATIVE_AI_API_KEY GEMINI_API_KEY ;;
        xai) printf '%s\n' XAI_API_KEY ;;
        deepseek) printf '%s\n' DEEPSEEK_API_KEY ;;
        mistral) printf '%s\n' MISTRAL_API_KEY ;;
        cohere) printf '%s\n' COHERE_API_KEY ;;
        opencode) printf '%s\n' OPENCODE_API_KEY ;;
        openrouter) printf '%s\n' OPENROUTER_API_KEY ;;
        vercel) printf '%s\n' AI_GATEWAY_API_KEY ;;
        helicone) printf '%s\n' HELICONE_API_KEY ;;
        huggingface) printf '%s\n' HF_TOKEN ;;
        llmgateway) printf '%s\n' LLMGATEWAY_API_KEY ;;
        zenmux) printf '%s\n' ZENMUX_API_KEY ;;
        groq) printf '%s\n' GROQ_API_KEY ;;
        cerebras) printf '%s\n' CEREBRAS_API_KEY ;;
        fireworks) printf '%s\n' FIREWORKS_API_KEY ;;
        together) printf '%s\n' TOGETHER_API_KEY ;;
        deepinfra) printf '%s\n' DEEPINFRA_API_KEY ;;
        nvidia) printf '%s\n' NVIDIA_API_KEY ;;
        baseten) printf '%s\n' BASETEN_API_KEY ;;
        nebius) printf '%s\n' NEBIUS_API_KEY ;;
        modal) printf '%s\n' MODAL_PROXY_TOKEN ;;
        venice) printf '%s\n' VENICE_API_KEY ;;
        ollama-cloud) printf '%s\n' OLLAMA_API_KEY ;;
        moonshot) printf '%s\n' MOONSHOT_API_KEY ;;
        minimax) printf '%s\n' MINIMAX_API_KEY ;;
        zai) printf '%s\n' ZHIPU_API_KEY ;;
        scaleway) printf '%s\n' SCALEWAY_API_KEY ;;
        ovhcloud) printf '%s\n' OVHCLOUD_API_KEY ;;
        stackit) printf '%s\n' STACKIT_API_KEY ;;
        amazon-bedrock) printf '%s\n' AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_REGION \
            AWS_BEARER_TOKEN_BEDROCK ;;
        azure) printf '%s\n' AZURE_RESOURCE_NAME AZURE_API_KEY ;;
        none) ;;
        *) return 1 ;;
    esac
}

opencode_opt_in() {
    local variable=$1 path=$2 resolved
    [[ "${!variable:-}" == 1 ]] || return 0
    resolved=$(cd -- "$path" 2>/dev/null && pwd -P) && [[ "$path" == /* && -d "$resolved" ]] \
        || { printf '%s: %s=1 but the directory does not exist: %s\n' "$AGENT_NAME" "$variable" "$path" >&2; return 1; }
    printf '%s' "$resolved"
}

# Runs before any engine query or state operation.
agent_validate() {
    local mode=$1 yolo=${HULL_SLATE_YOLO:-}
    if [[ -n "${HULL_SLATE_PROVIDER+x}" ]]; then
        opencode_provider_names "$HULL_SLATE_PROVIDER" "$mode" >/dev/null || {
            printf '%s: HULL_SLATE_PROVIDER must be one of: anthropic, openai, google, xai, deepseek, mistral, cohere, opencode, openrouter, vercel, helicone, huggingface, llmgateway, zenmux, groq, cerebras, fireworks, together, deepinfra, nvidia, baseten, nebius, modal, venice, ollama-cloud, moonshot, minimax, zai, scaleway, ovhcloud, stackit, amazon-bedrock, azure, none\n' \
                "$AGENT_NAME" >&2
            return 1
        }
    fi
    opencode_system_config=$(opencode_opt_in HULL_SLATE_SYSTEM_CONFIG /etc/opencode) || return 1
    case "${yolo,,}" in
        1|true|yes)
            if ((! shell_mode)) && [[ -n "${OPENCODE_CONFIG_CONTENT:-}" ]]; then
                printf '%s: HULL_SLATE_YOLO cannot be combined with OPENCODE_CONFIG_CONTENT; unset one of them\n' \
                    "$AGENT_NAME" >&2
                return 1
            fi
            ;;
    esac
}

# The opted-in system configuration, read-only from its physical directory. Global
# skills are the shared core's read-only HULL_SLATE_AGENTS_DIR=1 opt-in.
agent_mounts() {
    [[ -z "$opencode_system_config" ]] || agent_mount_specs+=("ro:$opencode_system_config:/etc/opencode")
}

# OpenCode's native variables, forwarded by name when set; in provider, audited
# and unrestricted modes also the selected HULL_SLATE_PROVIDER variable set; in
# unrestricted mode also the forwarded optional-traffic switches.
agent_environment() {
    local mode=$1 name
    agent_env=(OPENCODE_CONFIG OPENCODE_CONFIG_DIR OPENCODE_CONFIG_CONTENT OPENCODE_CLI_CONFIG_CONTENT
        OPENCODE_SERVER_PASSWORD)
    if [[ "$mode" == unrestricted ]]; then
        agent_env+=(OPENCODE_DISABLE_AUTOUPDATE OPENCODE_DISABLE_MODELS_FETCH OPENCODE_DISABLE_FREE_MODELS)
    fi
    if [[ "$mode" == provider || "$mode" == audited || "$mode" == unrestricted ]] && [[ -n "${HULL_SLATE_PROVIDER:-}" ]]; then
        while IFS= read -r name; do
            agent_env+=("$name")
        done < <(opencode_provider_names "$HULL_SLATE_PROVIDER" "$mode")
    fi
}

# Run server-backed OpenCode invocations with a private in-process server so
# concurrent containers never race on shared service.json files or leave
# detached daemons behind. Omit --standalone when the caller selects --standalone
# or --server, or invokes a subcommand that rejects it.
agent_command_args() {
    local token first='' second='' skip_next=0
    for token in "${args[@]}"; do
        if ((skip_next)); then
            skip_next=0
            continue
        fi
        case "$token" in
            --) break ;;
            --standalone|--server|--server=*) return 0 ;;
            --log-level|--completions|--prompt|-p|--session|-s) skip_next=1 ;;
            --*=*|-*) ;;
            *)
                if [[ -z "$first" ]]; then
                    first=$token
                elif [[ -z "$second" ]]; then
                    second=$token
                fi
                ;;
        esac
    done
    case "$first" in
        upgrade|update|uninstall|acp|service|pair|serve|machine) return 0 ;;
        debug)
            case "$second" in
                agents|config) ;;
                *) return 0 ;;
            esac
            ;;
        mcp)
            case "$second" in
                list|auth|logout) ;;
                *) return 0 ;;
            esac
            ;;
        plugin)
            case "$second" in
                list|check|update) ;;
                *) return 0 ;;
            esac
            ;;
    esac
    agent_mode_args=(--standalone)
}

# HULL_SLATE_YOLO: allow every user OpenCode permission request; the core
# skips it in shell mode and the qualification probe.
agent_approval_bypass() {
    agent_bypass_env=('OPENCODE_CONFIG_CONTENT={"permissions":[{"action":"*","resource":"*","effect":"allow"}]}')
}
