# Supported OpenCode Providers

`hull-slate` ships a single protected provider profile named **`opencode`** (`agent/policies/default.json`, revision `opencode-2026-12-06-v2`). In `provider` mode, the session CONNECT proxy allows outbound TLS (SNI-verified HTTPS on port `443`) **only** to the 32 fixed provider hosts listed below, while keeping optional background traffic (`OPENCODE_DISABLE_AUTOUPDATE=1`, `OPENCODE_DISABLE_MODELS_FETCH=1`) disabled.

> **Security trade-off:** The unified `opencode` profile trades single-vendor egress isolation for multi-provider flexibility across OpenCode's catalog. If you want a session restricted to a single provider host, supply a narrower custom policy via `HULL_SLATE_NETWORK_POLICY`.

## Supported providers (32 enabled hosts)

All 32 hosts are verified fixed HTTPS (`:443`) inference endpoints from the [OpenCode Providers directory](https://opencode.ai/v1/docs/providers) and the provider metadata (`models.opencode.ai/api.json`) read for OpenCode `2.6.5`.

| Provider | OpenCode ID | Enabled host (`:443`) | Credential variable | `HULL_SLATE_PROVIDER` value |
| --- | --- | --- | --- | --- |
| 302.AI | `302ai` | `api.302.ai` | `opencode auth login` *(non-POSIX env name)* | — |
| Anthropic | `anthropic` | `api.anthropic.com` | `ANTHROPIC_API_KEY` | `anthropic` |
| Baseten | `baseten` | `inference.baseten.co` | `BASETEN_API_KEY` | `baseten` |
| Cerebras | `cerebras` | `api.cerebras.ai` | `CEREBRAS_API_KEY` | `cerebras` |
| Cohere | `cohere` | `api.cohere.com` | `COHERE_API_KEY` | `cohere` |
| Deep Infra | `deepinfra` | `api.deepinfra.com` | `DEEPINFRA_API_KEY` | `deepinfra` |
| DeepSeek | `deepseek` | `api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek` |
| Fireworks AI | `fireworks-ai` | `api.fireworks.ai` | `FIREWORKS_API_KEY` | `fireworks` |
| Google Gemini API | `google` | `generativelanguage.googleapis.com` | `GOOGLE_API_KEY`, `GOOGLE_GENERATIVE_AI_API_KEY`, `GEMINI_API_KEY` | `google` |
| Groq | `groq` | `api.groq.com` | `GROQ_API_KEY` | `groq` |
| Helicone | `helicone` | `ai-gateway.helicone.ai` | `HELICONE_API_KEY` | `helicone` |
| Hugging Face | `huggingface` | `router.huggingface.co` | `HF_TOKEN` | `huggingface` |
| LLM Gateway | `llmgateway` | `api.llmgateway.io` | `LLMGATEWAY_API_KEY` | `llmgateway` |
| MiniMax | `minimax` | `api.minimax.io` | `MINIMAX_API_KEY` | `minimax` |
| Mistral | `mistral` | `api.mistral.ai` | `MISTRAL_API_KEY` | `mistral` |
| Modal | `modal` | `inference.us-west.modal.direct` | `MODAL_PROXY_TOKEN` | `modal` |
| Moonshot AI | `moonshotai` | `api.moonshot.ai` | `MOONSHOT_API_KEY` | `moonshot` |
| Nebius Token Factory | `nebius` | `api.tokenfactory.nebius.com` | `NEBIUS_API_KEY` | `nebius` |
| NVIDIA | `nvidia` | `integrate.api.nvidia.com` | `NVIDIA_API_KEY` | `nvidia` |
| Ollama Cloud | `ollama-cloud` | `ollama.com` | `OLLAMA_API_KEY` | `ollama-cloud` |
| OpenAI | `openai` | `api.openai.com` | `OPENAI_API_KEY` *(+ `OPENAI_BASE_URL` in `audited` and `unrestricted` modes)* | `openai` |
| OpenCode Models / Go | `opencode` | `opencode.ai` | `OPENCODE_API_KEY` | `opencode` |
| OpenRouter | `openrouter` | `openrouter.ai` | `OPENROUTER_API_KEY` | `openrouter` |
| OVHcloud AI Endpoints | `ovhcloud` | `oai.endpoints.kepler.ai.cloud.ovh.net` | `OVHCLOUD_API_KEY` | `ovhcloud` |
| Scaleway | `scaleway` | `api.scaleway.ai` | `SCALEWAY_API_KEY` | `scaleway` |
| STACKIT | `stackit` | `api.openai-compat.model-serving.eu01.onstackit.cloud` | `STACKIT_API_KEY` | `stackit` |
| Together AI | `togetherai` | `api.together.xyz` | `TOGETHER_API_KEY` | `together` |
| Venice AI | `venice` | `api.venice.ai` | `VENICE_API_KEY` | `venice` |
| Vercel AI Gateway | `vercel` | `ai-gateway.vercel.sh` | `AI_GATEWAY_API_KEY` | `vercel` |
| xAI | `xai` | `api.x.ai` | `XAI_API_KEY` | `xai` |
| Z.AI | `zai` | `api.z.ai` | `ZHIPU_API_KEY` | `zai` |
| ZenMux | `zenmux` | `zenmux.ai` | `ZENMUX_API_KEY` | `zenmux` |

## Authentication methods

Because the `opencode` profile declares no fixed `credential_env`, no provider API key is reserved or blocked by another profile. You can authenticate in any of three ways:

1. **Interactive credential storage (recommended for multi-provider use):**
   Run `hull-slate auth login` (or `opencode auth login` inside a session) to store API keys in `~/.local/share/opencode/auth.json`. Works for all 32 providers without exporting host environment variables.
2. **Explicit environment variable forwarding (`HULL_SLATE_ENV_VARS`):**
   Forward one or more host variables by name (space-separated), e.g.:
   ```bash
   HULL_SLATE_ENV_VARS="ANTHROPIC_API_KEY OPENAI_API_KEY GROQ_API_KEY" hull-slate
   ```
   On Windows (`hull-slate.ps1`), the shim carries every `OPENCODE_*` variable and the fixed-host providers' API-key variables to the distribution, while the Amazon Bedrock (`AWS_*`) and Azure (`AZURE_*`) variables, `OPENAI_BASE_URL` and any other variable need `HULL_SLATE_ENV_VARS` (with distribution paths for path values).
3. **Single-provider shorthand (`HULL_SLATE_PROVIDER`):**
   Set `HULL_SLATE_PROVIDER=<name>` in `provider`, `audited` or `unrestricted` mode to forward that provider's variable set by name. `offline` and `mirror` modes never forward provider variables, `provider` mode omits the base-URL override, and `OPENAI_BASE_URL` is forwarded in `audited` and `unrestricted` modes.

## Excluded providers and how to use them

Providers from the OpenCode directory that are **not** included in the base `opencode` profile fall into four categories:

- **Dynamic-host cloud providers** (wildcards are forbidden by the egress policy contract):
  - **Amazon Bedrock** (`bedrock-runtime.<region>.amazonaws.com`; `HULL_SLATE_PROVIDER=amazon-bedrock` forwards `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_REGION`, `AWS_BEARER_TOKEN_BEDROCK` in `unrestricted` or custom-policy sessions)
  - **Azure OpenAI / Cognitive Services** (`<resource>.openai.azure.com`, `<resource>.cognitiveservices.azure.com`; `HULL_SLATE_PROVIDER=azure` forwards `AZURE_RESOURCE_NAME`, `AZURE_API_KEY`)
  - **Google Vertex AI**, **Cloudflare AI Gateway / Workers AI**, **SAP AI Core**, **Snowflake Cortex**, **DigitalOcean**, **Poolside**
- **Browser-callback or account OAuth providers**:
  - **GitHub Copilot**, **GitLab Duo**, **xAI SuperGrok** (no host callback port is published into the sandbox)
- **Local / on-premises inference servers** (blocked by default because the egress proxy admits no loopback or private address implicitly):
  - **Ollama** (local), **LM Studio**, **llama.cpp**, **Atomic Chat**, **NVIDIA NIM on-prem**
  - Reach an exact local or LAN service by declaring it with `--hull-local add <http|https>://<host>:<port>` (for example `--hull-local add https://llm.lan:8443`); the endpoint admits only the local address class, and a private CA is trusted through `HULL_SLATE_TRUST_HOST_CA=1` (with `HULL_SLATE_CA_BUNDLE` when a non-default bundle is needed), without skipping certificate checks. See `docs/mirrors.md`.
- **Additional niche fixed-host Directory providers** outside the shipped 32-host profile (the `agent/profile.json` schema cap is 128 hosts per authentication method):
  - **Cortecs** (`api.cortecs.ai`), **Eden AI** (`api.edenai.run`, `api.eu.edenai.run`), **FrogBot** (`app.frogbot.ai`), **GMI Cloud** (`api.gmi-serving.com`), **IO.NET** (`api.intelligence.io.solutions`), **SCX.ai** (`api.scx.ai`)

To reach an unlisted fixed-host HTTPS endpoint in `provider` mode, create an operator-owned policy JSON file and pass it via `HULL_SLATE_NETWORK_POLICY` and `HULL_SLATE_NETWORK_PROFILE` (see [docs/network-contract.md](../../../docs/network-contract.md)).

## Network profile

A managed launch selects `provider` by default; without the provider settings
the launch stops with setup guidance before engine calls and state creation.
Every session gets a private engine unless `HULL_SLATE_ENGINE=0`; host
delegation (`HULL_SLATE_PODMAN=1`) is rejected in every mode. Restricted agents
have no direct route, external resolver, UDP/QUIC, host/LAN/metadata access or
proxy administration access. Workspace and application settings (including
`opencode.json` and `OPENCODE_CONFIG*`), plugins and permission settings, YOLO
and shell mode cannot broaden the outer policy. The relay sets
`NO_PROXY=localhost,127.0.0.1,::1`; OpenTUI reaches the private `--standalone`
in-process OpenCode server over loopback without the relay. Named Unix sockets
and host services are unavailable.

### Provider profile

| Profile | Destinations | Authentication | Status |
| --- | --- | --- | --- |
| `opencode` | 32 fixed HTTPS:443 provider hosts (see [the provider table](providers.md)) | `hull-slate auth login`, `HULL_SLATE_ENV_VARS`, or `HULL_SLATE_PROVIDER` | Verified against the OpenCode `2.6.5` provider metadata and logging-proxy checks; live `opencode-zen` free model verified |

Because the single `opencode` profile declares no fixed `credential_env`, no
provider API key is reserved by another profile. In `provider`, `audited` and
`unrestricted` modes, `HULL_SLATE_PROVIDER` forwards the selected provider's
API-key variables by name (`OPENAI_BASE_URL` is forwarded only in `audited`
and `unrestricted` modes), `HULL_SLATE_ENV_VARS` can forward any provider keys
explicitly, and keys stored by `hull-slate auth login` work without environment
forwarding. Offline and mirror sessions forward no provider variable. Operators
who want single-host egress isolation can supply a narrower custom policy via
`HULL_SLATE_NETWORK_POLICY`. Dynamic-host cloud providers (Bedrock, Azure,
Vertex, SAP AI Core, Snowflake Cortex), browser-callback OAuth logins, and local
inference servers have no base profile and are unsupported in restricted modes
(see [the provider table](providers.md)).

### Dependency mirror and restricted settings

`mirror`, `audited` and `provider` sessions can read operator-approved dependency
repositories (RPM/DNF, Maven, PyPI, npm, Cargo, Go) through the confined
loopback HTTP endpoint (`http://127.0.0.1:18081/mirror/`) multiplexed over the
session's sole preconnected channel to the trusted egress proxy, which connects
over verified HTTPS to each approved upstream. Only bodyless `GET` and `HEAD`
requests on approved protocol routes are permitted; client credentials are
stripped, cache reuse is bounded, and nested containers reach the loopback
mirror only with `--network=host`. `offline` sessions never activate mirror
profiles even when `.hull-mirrors.json` or default toolchains name them; manage
profiles on the host with `--hull-mirror`.
Go mirroring keeps checksum verification enabled. An upstream can declare a
separate verified HTTPS checksum database origin under `sumdb`; when it does,
the mirror answers the Go support probe locally and forwards only approved
checksum routes. On strict path-segment ancestors, the local HTTP `404`
response applies to discovery probes alone. Module downloads and checksum
lookups still require an approved module prefix. Unknown workspace selections
warn; missing profiles suggested only by default toolchains are omitted
silently.

Restricted sessions set `OPENCODE_DISABLE_AUTOUPDATE=1` and
`OPENCODE_DISABLE_MODELS_FETCH=1` after forwarding and after the toolchain
variables. A toolchain cannot set any `OPENCODE_` or provider variable: the
launcher leaves it out with a warning. In 2.6.5, `OPENCODE_DISABLE_MODELS_FETCH`
suppresses requests to `models.opencode.ai` and leaves the bundled catalog
available, and `OPENCODE_DISABLE_AUTOUPDATE` suppresses startup update checks
even with `autoupdate: true`. The earlier v1 toggles (`..._DEFAULT_PLUGINS`,
`..._LSP_DOWNLOAD`, `..._SHARE`), `..._PERMISSION`, and
`..._SERVER_USERNAME` were removed in OpenCode v2 and are not forwarded or set
by `hull-slate`. `OPENCODE_DISABLE_FREE_MODELS` is forwarded by name in
`unrestricted` sessions and left unforced in restricted sessions so
`opencode-zen` free tiers stay available. Explicit `opencode upgrade` or
configured plugin downloads target hosts outside the `opencode` profile and are
denied by the proxy.

### Intentional differences and port status

The product definition carries the OpenCode profile values and hooks: `opencode`
command, executable temporary storage, `HULL_SLATE_YOLO`, `HULL_SLATE_PROVIDER`,
`HULL_SLATE_SYSTEM_CONFIG`, fixed XDG bases, native OpenCode variable forwarding
and `--standalone` server-backed invocations. The OpenCode image copies
`network/relay.py`, `network/mux.py` and `network/revisions.py`.

Shared copy, identifier scan, suites, guard, mux, policy, feasibility,
qualification, wrapper integration, restricted runtime, setup and guided setup
results are recorded in the validation record. Authenticated provider checks
remain operator-run pending; LSP servers are not preinstalled and cannot be
downloaded in restricted modes, and plugins named in configuration cannot be
installed from npm.
