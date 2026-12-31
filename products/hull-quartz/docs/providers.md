# Supported Pi Providers

`hull-quartz` ships a single protected provider profile named **`pi`** (`agent/policies/default.json`, revision `pi-2026-12-07-v3`). In `provider` mode, the session CONNECT proxy allows outbound TLS (SNI-verified HTTPS on port `443`) **only** to the 35 fixed provider hosts listed below (covering 38 built-in Pi providers), while keeping optional background traffic (`PI_OFFLINE=1`, `PI_SKIP_VERSION_CHECK=1`) disabled.

> **Security trade-off:** The unified `pi` profile trades single-vendor egress isolation for multi-provider flexibility across Pi's catalog. If you want a session restricted to a single provider host, supply a narrower custom policy via `HULL_QUARTZ_NETWORK_POLICY`.

## Supported providers (38 built-in Pi providers across 35 enabled hosts)

All 35 hosts are verified fixed HTTPS (`:443`) inference endpoints from the [Pi Providers documentation](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/providers.md) and Pi's provider catalog (`packages/ai/catalog/providers/`, `packages/ai/src/env-api-keys.ts`, `packages/ai/src/api/cloudflare.ts`, and `packages/ai/src/providers/radius-config.ts`, verified on pinned Pi `1.8.0` and rechecked on `1.10.0` on 2026-12-20 and on `1.12.0` on 2026-12-27).

| Provider | Pi ID | Enabled host (`:443`) | Credential variable(s) | `HULL_QUARTZ_PROVIDER` value |
| --- | --- | --- | --- | --- |
| Ant Ling | `ant-ling` | `api.ant-ling.com` | `ANT_LING_API_KEY` | `ant-ling` |
| Anthropic | `anthropic` | `api.anthropic.com` | `ANTHROPIC_API_KEY`, `ANTHROPIC_OAUTH_TOKEN`, `ANTHROPIC_AUTH_TOKEN` | `anthropic` |
| Baseten | `baseten` | `inference.baseten.co` | `BASETEN_API_KEY` | `baseten` |
| Cerebras | `cerebras` | `api.cerebras.ai` | `CEREBRAS_API_KEY` | `cerebras` |
| Cloudflare AI Gateway | `cloudflare-ai-gateway` | `gateway.ai.cloudflare.com` | `CLOUDFLARE_API_KEY`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_GATEWAY_ID` | `cloudflare-ai-gateway` |
| Cloudflare Workers AI | `cloudflare-workers-ai` | `api.cloudflare.com` | `CLOUDFLARE_API_KEY`, `CLOUDFLARE_ACCOUNT_ID` | `cloudflare-workers-ai` |
| DeepSeek | `deepseek` | `api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek` |
| Fireworks | `fireworks` | `api.fireworks.ai` | `FIREWORKS_API_KEY` | `fireworks` |
| Google Gemini | `google` | `generativelanguage.googleapis.com` | `GEMINI_API_KEY` | `google` |
| Groq | `groq` | `api.groq.com` | `GROQ_API_KEY` | `groq` |
| Hugging Face | `huggingface` | `router.huggingface.co` | `HF_TOKEN` | `huggingface` |
| Kimi For Coding | `kimi-coding` | `api.kimi.com` | `KIMI_API_KEY` | `kimi-coding` |
| Meta | `meta` | `api.meta.ai` | `META_API_KEY` | `meta` |
| MiniMax | `minimax` | `api.minimax.io` | `MINIMAX_API_KEY` | `minimax` |
| MiniMax (China) | `minimax-cn` | `api.minimaxi.com` | `MINIMAX_CN_API_KEY` | `minimax-cn` |
| Mistral | `mistral` | `api.mistral.ai` | `MISTRAL_API_KEY` | `mistral` |
| Moonshot AI | `moonshotai` | `api.moonshot.ai` | `MOONSHOT_API_KEY` | `moonshotai` |
| Moonshot AI (China) | `moonshotai-cn` | `api.moonshot.cn` | `MOONSHOT_API_KEY` | `moonshotai-cn` |
| NVIDIA NIM | `nvidia` | `integrate.api.nvidia.com` | `NVIDIA_API_KEY` | `nvidia` |
| OpenAI | `openai` | `api.openai.com` | `OPENAI_API_KEY` *(+ `OPENAI_BASE_URL` in `audited` and `unrestricted` modes)* | `openai` |
| OpenCode Go | `opencode-go` | `opencode.ai` | `OPENCODE_API_KEY` | `opencode-go` |
| OpenCode Zen | `opencode` | `opencode.ai` | `OPENCODE_API_KEY` | `opencode` |
| OpenRouter | `openrouter` | `openrouter.ai` | `OPENROUTER_API_KEY` | `openrouter` |
| Qwen Token Plan (Individual) | `qwen-token-plan-individual` | `token-plan.maas.qwencloudapi.com` | `QWEN_TOKEN_PLAN_INDIVIDUAL_API_KEY`, `QWEN_TOKEN_PLAN_API_KEY` | `qwen-token-plan-individual` |
| Qwen Token Plan (Individual, China) | `qwen-token-plan-individual-cn` | `token-plan.maas.qianwenaiapi.com` | `QWEN_TOKEN_PLAN_INDIVIDUAL_CN_API_KEY`, `QWEN_TOKEN_PLAN_CN_API_KEY` | `qwen-token-plan-individual-cn` |
| Qwen Token Plan (Team) | `qwen-token-plan` | `token-plan.maas.qwencloudapi.com` | `QWEN_TOKEN_PLAN_TEAM_API_KEY`, `QWEN_TOKEN_PLAN_API_KEY` | `qwen-token-plan` |
| Qwen Token Plan (Team, China) | `qwen-token-plan-cn` | `token-plan.maas.qianwenaiapi.com` | `QWEN_TOKEN_PLAN_TEAM_CN_API_KEY`, `QWEN_TOKEN_PLAN_CN_API_KEY` | `qwen-token-plan-cn` |
| Radius | `radius` | `radius.pi.dev` | `RADIUS_API_KEY` | `radius` |
| Together AI | `together` | `api.together.ai` | `TOGETHER_API_KEY` | `together` |
| TypeSafe | `typesafe` | `api.typesafe.ai` | `TYPESAFE_API_KEY` | `typesafe` |
| Vercel AI Gateway | `vercel-ai-gateway` | `ai-gateway.vercel.sh` | `AI_GATEWAY_API_KEY` | `vercel-ai-gateway` |
| xAI | `xai` | `api.x.ai` | `XAI_API_KEY` | `xai` |
| Xiaomi MiMo | `xiaomi` | `api.xiaomimimo.com` | `XIAOMI_API_KEY` | `xiaomi` |
| Xiaomi MiMo Token Plan (Amsterdam) | `xiaomi-token-plan-ams` | `token-plan-ams.xiaomimimo.com` | `XIAOMI_TOKEN_PLAN_AMS_API_KEY` | `xiaomi-token-plan-ams` |
| Xiaomi MiMo Token Plan (China) | `xiaomi-token-plan-cn` | `token-plan-cn.xiaomimimo.com` | `XIAOMI_TOKEN_PLAN_CN_API_KEY` | `xiaomi-token-plan-cn` |
| Xiaomi MiMo Token Plan (Singapore) | `xiaomi-token-plan-sgp` | `token-plan-sgp.xiaomimimo.com` | `XIAOMI_TOKEN_PLAN_SGP_API_KEY` | `xiaomi-token-plan-sgp` |
| ZAI Coding Plan (China) | `zai-coding-cn` | `open.bigmodel.cn` | `ZAI_CODING_CN_API_KEY` | `zai-coding-cn` |
| ZAI Coding Plan (Global) | `zai` | `api.z.ai` | `ZAI_API_KEY` | `zai` |

## Authentication methods

Because the `pi` profile declares no fixed `credential_env`, no provider API key is reserved or blocked by another profile. You can authenticate in any of three ways:

1. **Interactive credential storage (recommended for multi-provider use):**
   Run `/login` inside an interactive Pi session to store API keys in `~/.pi/agent/auth.json`. Works for all 38 supported fixed-host providers without exporting host environment variables.
2. **Explicit environment variable forwarding (`HULL_QUARTZ_ENV_VARS`):**
   Forward one or more host variables by name (space-separated), e.g.:
   ```bash
   HULL_QUARTZ_ENV_VARS="ANTHROPIC_API_KEY OPENAI_API_KEY GROQ_API_KEY" hull-quartz
   ```
   Desktop launchers (`hull-quartz.sh` on macOS and `hull-quartz.ps1` on Windows) also honor `native.forwarded_env` in `agent/profile.json` under the shared host-to-guest blocklist; list any additional variables in `HULL_QUARTZ_ENV_VARS`.
3. **Single-provider shorthand (`HULL_QUARTZ_PROVIDER`):**
   Set `HULL_QUARTZ_PROVIDER=<name>` in `provider`, `audited` or `unrestricted` mode to forward that provider's variable set by name. `offline` and `mirror` modes never forward provider variables, `provider` mode omits the base-URL overrides, and `OPENAI_BASE_URL` / `AZURE_OPENAI_BASE_URL` are forwarded in `audited` and `unrestricted` modes.

## Excluded providers and how to use them

Providers from Pi's catalog that are **not** included in the base `pi` profile fall into three categories:

- **Dynamic-host cloud providers** (wildcards are forbidden by the egress policy contract):
  - **Amazon Bedrock** (`bedrock-runtime.<region>.amazonaws.com`; `HULL_QUARTZ_PROVIDER=amazon-bedrock` forwards `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_REGION`, `AWS_DEFAULT_REGION`, `AWS_BEARER_TOKEN_BEDROCK` in `unrestricted` or custom-policy sessions)
  - **Azure OpenAI / Microsoft Foundry** (`<resource>.ai.azure.com`, `<resource>.openai.azure.com`, `<resource>.cognitiveservices.azure.com`; `HULL_QUARTZ_PROVIDER=azure` forwards `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_RESOURCE_NAME`, `AZURE_OPENAI_DEPLOYMENT_NAME_MAP`, `AZURE_OPENAI_API_VERSION`, plus `AZURE_OPENAI_BASE_URL` in `audited` and `unrestricted` modes)
  - **Google Vertex AI** (`<location>-aiplatform.googleapis.com`; `HULL_QUARTZ_PROVIDER=google-vertex` forwards `GOOGLE_CLOUD_API_KEY`, `GOOGLE_CLOUD_PROJECT`, `GCLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`)
- **Subscription / OAuth-only providers** (require browser callbacks or multi-host OAuth token exchanges outside the fixed inference allowlist):
  - **GitHub Copilot** (`github-copilot`), **OpenAI Codex** (`openai-codex`), and browser-callback OAuth subscription flows (Claude Pro/Max, ChatGPT Plus/Pro)
- **Local / on-premises inference servers** (blocked by default because the egress proxy admits no loopback or private address implicitly):
  - **Ollama** (local), **LM Studio**, **llama.cpp**, **LiteLLM**, and custom regional/proxy overrides (such as `us.openrouter.ai`)
  - Reach an exact local or LAN service by declaring it with `--hull-local add <http|https>://<host>:<port>` (for example `--hull-local add https://llm.lan:8443`); the endpoint admits only the local address class, and a private CA is trusted through `HULL_QUARTZ_TRUST_HOST_CA=1` (with `HULL_QUARTZ_CA_BUNDLE` when a non-default bundle is needed), without skipping certificate checks. See `docs/mirrors.md`.

To reach an unlisted fixed-host HTTPS endpoint in `provider` mode, create an operator-owned policy JSON file and pass it via `HULL_QUARTZ_NETWORK_POLICY` and `HULL_QUARTZ_NETWORK_PROFILE` (see [docs/network-contract.md](../../../docs/network-contract.md)).

## Network profile

A managed launch selects `provider` by default; without the provider settings
the launch stops with setup guidance before engine calls and state creation.
Restricted modes use the shared guard, relay and trusted proxy. The launcher
rejects `HULL_QUARTZ_PODMAN=1` before engine queries with migration guidance
pointing to image toolchains (`--hull-toolchain add`), and earlier names such as
`PI_NETWORK` have no effect. Every session gets a private engine unless
`HULL_QUARTZ_ENGINE=0`; engine and container share the session's network
namespace and no host socket is exposed. Pi has no tool-approval layer, so the
guard and proxy are the only enforcement.

### Provider profile

| Profile | Destinations | Authentication | Status |
| --- | --- | --- | --- |
| `pi` | 35 verified fixed HTTPS:443 hosts covering 38 built-in Pi providers (see [the provider table](providers.md)) | Interactive `/login` (`~/.pi/agent/auth.json`), `HULL_QUARTZ_ENV_VARS`, or `HULL_QUARTZ_PROVIDER` | Inventory confirmed against `earendil-works/pi` `v1.8.0` on 2026-12-07 (`pi-2026-12-07-v3`) and rechecked on `v1.10.0` on 2026-12-20 and on `v1.12.0` on 2026-12-27; per-provider live API-key calls pending operator verification |

The unified `pi` profile trades single-vendor egress isolation for
multi-provider flexibility across Pi's built-in fixed-host catalog. Operators
who need single-host isolation can pass a narrower custom policy via
`HULL_QUARTZ_NETWORK_POLICY` and `HULL_QUARTZ_NETWORK_PROFILE`.

Because `pi` declares no fixed `credential_env`, no provider API key is reserved
by another profile. In `provider`, `audited` and `unrestricted` modes,
`HULL_QUARTZ_PROVIDER` optionally forwards one provider's variable set by name
(`OPENAI_BASE_URL` and `AZURE_OPENAI_BASE_URL` are forwarded only in `audited`
and `unrestricted` modes), and `HULL_QUARTZ_ENV_VARS` can forward any needed
variables explicitly. `offline` and `mirror` modes forward no provider variable.
Dynamic-host cloud providers (Amazon Bedrock, Azure OpenAI, Google Vertex AI),
subscription/OAuth-only providers (GitHub Copilot, OpenAI Codex, browser-callback
logins), custom base URLs, and local model servers are outside the base `pi`
profile (see [the provider table](providers.md)).

Restricted sessions set `PI_OFFLINE=1` and `PI_SKIP_VERSION_CHECK=1` after
forwarding. On Pi 1.5.2, these settings with `PI_TELEMETRY=0` suppressed
startup requests to `pi.dev` and GitHub in the TUI even with update checks and
telemetry enabled in the user's settings. Pi 1.7.0 removed `PI_TELEMETRY` with
its telemetry reporting. `mirror`, `audited` and `provider` sessions can read
approved packages from configured registries; `audited` also permits recorded
public HTTPS on port 443. Use unrestricted maintenance for extensions that need
endpoints outside the active mode's rules.

MCP clients use the same destination policy as model requests. The provider
guard denied the out-of-profile host set in the user-level `mcp.json`. Pi's
MCP OAuth listener bound on the private loopback and accepted a synthetic
callback from inside the session.

### Dependency routes

The operator approves HTTPS routes with `--hull-mirror`. Mirror mode serves
approved package requests at `http://127.0.0.1:18081/mirror/` without provider
CONNECT. Audited mode serves the same mirror and also admits recorded public
HTTPS CONNECT on port 443; provider mode carries mirror traffic and exact-profile
CONNECT on the guarded channel.
Installed defaults, workspace names from `.hull-mirrors.json` and eligible
toolchain `registries` determine which routes are active for one session.
Offline mode creates no external channel. The trusted service connects upstream
using verified HTTPS and sends credential-free GET and HEAD requests. Approved
upstreams can see the request paths and timing. Separate artifact prefixes, a Go
checksum database origin and any exact LAN address scope must come from the
protected profile.

### Intentional differences and port status

The product definition carries Pi's profile values and hooks: `pi` command at
`/usr/local/bin/pi`, `.version` as an installed build input, no credential
variable (`AGENT_CREDENTIALS=(pi=)`), protected `PI_OFFLINE=1` and
`PI_SKIP_VERSION_CHECK=1` in restricted sessions, `HULL_QUARTZ_PROVIDER`,
`PI_VERSION`, and the `HULL_QUARTZ_YOLO` notice. The Pi image installs
`fd-find` in its own step, links `fd`, and copies `network/relay.py`,
`network/mux.py` and `network/revisions.py`; the staleness hash covers all
three.

Shared suite, guard, mux, policy, feasibility and qualification results and
synthetic wrapper checks are recorded in the validation record; prepared
runtime checks and authenticated provider checks are operator-run follow-up.

## Updating the pinned Pi release

1. Choose a Pi release or base image digest that the update admission policy
   admits (`hull` `docs/propagation.md`, "Updating pinned upstream inputs").
2. Change `.version` or the base digest. For a Pi release, set `tested.cli` in
   `agent/policies/default.json` to the same version, and compare Pi's provider
   metadata with `pi_provider_names`, `native.forwarded_env`, the `pi` hosts and
   `docs/providers.md`.
3. From an assembled product tree, rebuild directly with
   `HULL_QUARTZ_NETWORK=unrestricted HULL_QUARTZ_MAINTENANCE=1 ./hull-quartz.sh --hull-build`.
   On a TLS-intercepting network, also set `HULL_QUARTZ_TRUST_HOST_CA=1`, with
   `HULL_QUARTZ_CA_BUNDLE` when needed, so apt and npm receive the bundle only
   through the temporary `build-ca` secret handling.
4. Rerun `--hull-setup`, or `--hull-qualify` on a manually prepared
   installation.
5. Record the outcome in the applicable release record under
   `docs/validation/`, or state change verification in the change's
   `verification.md` or maintenance verification in the commit message as
   directed by `docs/validation/README.md`.
