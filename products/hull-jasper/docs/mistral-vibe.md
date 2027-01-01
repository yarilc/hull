# Mistral Vibe

hull-jasper runs Mistral Vibe (vibe) with Hull's container, filesystem, and
egress controls. See the [shared setup guide](../../../docs/templates/setup.md.tmpl),
[network contract](../../../docs/network-contract.md), and
[validation guide](../../../docs/validation/README.md).

## Authentication

The mistral-account provider uses Vibe's device-code flow and permits
auth.mistral.ai, api.mistral.ai, console.mistral.ai, and chat.mistral.ai.
The chat host serves Vibe managed configuration at
`/api/v1/code/managed-config` once per startup. Run `hull-jasper --setup` to
start sign-in. The mistral-api provider permits only
api.mistral.ai and forwards MISTRAL_API_KEY by name.

Vibe stores authentication method state under ~/.vibe. After using
mistral-account, run hull-jasper logout before switching to mistral-api,
or select an isolated HULL_JASPER_STATE_DIR. Regional API hosts
(api.eu.mistral.ai and api.us.mistral.ai) are not allowed by default; add
them only through a reviewed custom policy extension.

## Runtime controls and state

HULL_JASPER_YOLO=1 enables Vibe's --auto-approve option for interactive and
prompt sessions in every network mode. Shell mode and qualification probes,
utility commands and setup do not receive the option.

Vibe state is stored in ~/.vibe (VIBE_HOME). Vibe's optional ~/.agents
directory is mounted only when HULL_JASPER_AGENTS_DIR=1 is selected.

## Updating the image

The image pins standalone CPython and Mistral Vibe in Containerfile.agent.
Follow the update admission process in docs/propagation.md. Update
CPYTHON_VERSION together with both architecture-specific CPYTHON_URL_* values
and their verified CPYTHON_SHA256_* digests. Update MISTRAL_VIBE_VERSION and
synchronize policy['tested']['cli'] with that pin.
