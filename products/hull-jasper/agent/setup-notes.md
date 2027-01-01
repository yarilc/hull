<!-- setup-notes: intro -->
Mistral Vibe uses separate mistral-account (device-code) and mistral-api
(API key) provider profiles. See the Mistral Vibe product notes.

<!-- setup-notes: preparation -->
Basic setup selects provider networking and mistral-account. Advanced setup
can choose mistral-api, state mode, HULL_JASPER_YOLO, network settings,
resource budgets, and host CA trust. Setup does not collect API keys or make
model requests. Shared state uses ~/.vibe; choose isolated state when
switching authentication methods.

<!-- setup-notes: readiness -->
For account authentication, use the device-code instructions printed by
hull-jasper --setup. For API authentication, export MISTRAL_API_KEY before
launch. Provider mode forwards that variable only for mistral-api; other
network modes require explicit HULL_JASPER_ENV_VARS=MISTRAL_API_KEY.

Vibe may persist the account authentication mechanism in ~/.vibe. Run
hull-jasper logout before changing to API key auth, or use an isolated
HULL_JASPER_STATE_DIR. Regional API hosts require a reviewed custom policy
extension.
