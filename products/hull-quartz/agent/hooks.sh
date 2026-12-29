# shellcheck shell=bash disable=SC2034,SC2154

# The variables one HULL_QUARTZ_PROVIDER value forwards (the provider
# metadata of the pinned Pi release; see docs/providers.md).
# Pass mode as $2; base-URL overrides are only forwarded in audited and unrestricted modes.
pi_provider_names() {
    local provider=$1 mode=${2:-unrestricted}
    case "$provider" in
        anthropic) printf '%s\n' ANTHROPIC_API_KEY ANTHROPIC_OAUTH_TOKEN ANTHROPIC_AUTH_TOKEN ;;
        ant-ling) printf '%s\n' ANT_LING_API_KEY ;;
        openai)
            printf '%s\n' OPENAI_API_KEY
            if [[ "$mode" == audited || "$mode" == unrestricted ]]; then
                printf '%s\n' OPENAI_BASE_URL
            fi
            ;;
        deepseek) printf '%s\n' DEEPSEEK_API_KEY ;;
        nvidia) printf '%s\n' NVIDIA_API_KEY ;;
        google) printf '%s\n' GEMINI_API_KEY ;;
        mistral) printf '%s\n' MISTRAL_API_KEY ;;
        groq) printf '%s\n' GROQ_API_KEY ;;
        cerebras) printf '%s\n' CEREBRAS_API_KEY ;;
        xai) printf '%s\n' XAI_API_KEY ;;
        openrouter) printf '%s\n' OPENROUTER_API_KEY ;;
        vercel-ai-gateway) printf '%s\n' AI_GATEWAY_API_KEY ;;
        zai) printf '%s\n' ZAI_API_KEY ;;
        zai-coding-cn) printf '%s\n' ZAI_CODING_CN_API_KEY ;;
        opencode|opencode-go) printf '%s\n' OPENCODE_API_KEY ;;
        radius) printf '%s\n' RADIUS_API_KEY ;;
        typesafe) printf '%s\n' TYPESAFE_API_KEY ;;
        huggingface) printf '%s\n' HF_TOKEN ;;
        fireworks) printf '%s\n' FIREWORKS_API_KEY ;;
        together) printf '%s\n' TOGETHER_API_KEY ;;
        baseten) printf '%s\n' BASETEN_API_KEY ;;
        kimi-coding) printf '%s\n' KIMI_API_KEY ;;
        meta) printf '%s\n' META_API_KEY ;;
        minimax) printf '%s\n' MINIMAX_API_KEY ;;
        minimax-cn) printf '%s\n' MINIMAX_CN_API_KEY ;;
        moonshotai|moonshotai-cn) printf '%s\n' MOONSHOT_API_KEY ;;
        qwen-token-plan) printf '%s\n' QWEN_TOKEN_PLAN_TEAM_API_KEY QWEN_TOKEN_PLAN_API_KEY ;;
        qwen-token-plan-cn) printf '%s\n' QWEN_TOKEN_PLAN_TEAM_CN_API_KEY QWEN_TOKEN_PLAN_CN_API_KEY ;;
        qwen-token-plan-individual) printf '%s\n' QWEN_TOKEN_PLAN_INDIVIDUAL_API_KEY QWEN_TOKEN_PLAN_API_KEY ;;
        qwen-token-plan-individual-cn) printf '%s\n' QWEN_TOKEN_PLAN_INDIVIDUAL_CN_API_KEY QWEN_TOKEN_PLAN_CN_API_KEY ;;
        xiaomi) printf '%s\n' XIAOMI_API_KEY ;;
        xiaomi-token-plan-cn) printf '%s\n' XIAOMI_TOKEN_PLAN_CN_API_KEY ;;
        xiaomi-token-plan-ams) printf '%s\n' XIAOMI_TOKEN_PLAN_AMS_API_KEY ;;
        xiaomi-token-plan-sgp) printf '%s\n' XIAOMI_TOKEN_PLAN_SGP_API_KEY ;;
        cloudflare-workers-ai) printf '%s\n' CLOUDFLARE_API_KEY CLOUDFLARE_ACCOUNT_ID ;;
        cloudflare-ai-gateway) printf '%s\n' CLOUDFLARE_API_KEY CLOUDFLARE_ACCOUNT_ID CLOUDFLARE_GATEWAY_ID ;;
        amazon-bedrock) printf '%s\n' AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_REGION \
            AWS_DEFAULT_REGION AWS_BEARER_TOKEN_BEDROCK ;;
        azure)
            printf '%s\n' AZURE_OPENAI_API_KEY AZURE_OPENAI_RESOURCE_NAME \
                AZURE_OPENAI_DEPLOYMENT_NAME_MAP AZURE_OPENAI_API_VERSION
            if [[ "$mode" == audited || "$mode" == unrestricted ]]; then
                printf '%s\n' AZURE_OPENAI_BASE_URL
            fi
            ;;
        google-vertex) printf '%s\n' GOOGLE_CLOUD_API_KEY GOOGLE_CLOUD_PROJECT GCLOUD_PROJECT GOOGLE_CLOUD_LOCATION ;;
        none) ;;
        *) return 1 ;;
    esac
}

# Runs before any engine query or state operation.
agent_validate() {
    local mode=$1
    if [[ -n "${HULL_QUARTZ_PROVIDER+x}" ]]; then
        pi_provider_names "$HULL_QUARTZ_PROVIDER" "$mode" >/dev/null || {
            printf '%s: HULL_QUARTZ_PROVIDER must be one of: anthropic, ant-ling, openai, deepseek, nvidia, google, mistral, groq, cerebras, xai, openrouter, vercel-ai-gateway, zai, zai-coding-cn, opencode, opencode-go, radius, typesafe, huggingface, fireworks, together, baseten, kimi-coding, meta, minimax, minimax-cn, moonshotai, moonshotai-cn, qwen-token-plan, qwen-token-plan-cn, qwen-token-plan-individual, qwen-token-plan-individual-cn, xiaomi, xiaomi-token-plan-cn, xiaomi-token-plan-ams, xiaomi-token-plan-sgp, cloudflare-workers-ai, cloudflare-ai-gateway, amazon-bedrock, azure, google-vertex, none\n' \
                "$AGENT_NAME" >&2
            return 1
        }
    fi
}

# In provider, audited and unrestricted modes, forward the selected
# HULL_QUARTZ_PROVIDER variable set by name when set. Offline and mirror modes
# forward no provider variable.
agent_environment() {
    local mode=$1 name
    agent_env=()
    if [[ "$mode" == provider || "$mode" == audited || "$mode" == unrestricted ]] && [[ -n "${HULL_QUARTZ_PROVIDER:-}" ]]; then
        while IFS= read -r name; do
            agent_env+=("$name")
        done < <(pi_provider_names "$HULL_QUARTZ_PROVIDER" "$mode")
    fi
}

# Every build installs the Pi release named by the first line of .version.
agent_build_args() {
    local version=''
    [[ -f "$script_dir/.version" ]] && IFS= read -r version <"$script_dir/.version" || true
    version=${version//[[:space:]]/}
    [[ -n "$version" ]] || { printf '%s: .version is missing or empty\n' "$AGENT_NAME" >&2; return 1; }
    agent_build_args=("PI_VERSION=$version")
}

# Pi runs its tools without approval prompts: there is nothing to bypass.
agent_approval_bypass() {
    printf '%s: HULL_QUARTZ_YOLO has no effect: Pi has no tool-approval layer and the container is the only boundary\n' \
        "$AGENT_NAME" >&2
}
