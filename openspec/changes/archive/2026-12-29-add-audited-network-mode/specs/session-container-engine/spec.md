## MODIFIED Requirements

### Requirement: Engine shares the session network boundary
The engine and every container it runs SHALL have no network path other than the session's:
- an offline session's engine SHALL reach no external service;
- the engine of a `mirror`, `audited` or `provider` session SHALL reach only the session's dependency mirror and the CONNECT and plain-HTTP destinations that the session admits, through the session's trusted frontends;
- an unrestricted session's engine SHALL have the session's network.

#### Scenario: Offline nested container
- **WHEN** a container started by an offline session's engine tries direct DNS, TCP or UDP to an external address, or the engine tries to pull an image
- **THEN** every attempt fails, and no network path appears that the session lacks

#### Scenario: Interfaces of a restricted session with an engine
- **WHEN** a restricted session with an engine lists the interfaces of its network namespace (`/proc/net/dev`)
- **THEN** only loopback is present, although the host's `/sys`, which Podman bind-mounts read-only into a container that joins another network namespace, lists the host's interfaces

#### Scenario: Unrestricted pull
- **WHEN** an unrestricted session's engine pulls an image that is not in the library
- **THEN** the pull uses the session's network and the image stays in the session's storage

#### Scenario: Pull in an egress session
- **WHEN** the engine of an `audited` session pulls an image from a public registry, or the engine of a `mirror` or `provider` session pulls from a registry whose hosts the session admits through tunnel grants, provider destinations or declared local endpoints
- **THEN** every registry and redirect connection goes through the trusted proxy under the session's rules, the session's traffic log records each tunnel, and the image stays in the session's storage

#### Scenario: Registry host the session does not admit
- **WHEN** the engine of a `mirror` session pulls from a registry host without a tunnel grant or local endpoint
- **THEN** the pull fails, the proxy records the denied `connect`, and no direct connection is attempted

#### Scenario: Dependency download from a nested container or build
- **WHEN** a nested container or a build `RUN` joins the engine's network namespace with `--network=host` in a restricted session with an active mirror profile
- **THEN** the child can fetch an approved dependency from the session's loopback mirror
- **AND** access uses the same approved routes as the session and gives the child no host networking, external DNS or direct upstream connection

#### Scenario: Networking disabled for a nested operation
- **WHEN** a nested container or build step runs with `--network=none`
- **THEN** it cannot reach the session's mirror endpoint

## ADDED Requirements

### Requirement: Engine proxy variables in egress modes
In `mirror`, `audited` and `provider` sessions the engine container SHALL receive fixed loopback proxy settings: `HTTP_PROXY`, `HTTPS_PROXY`, `http_proxy` and `https_proxy` set to `http://127.0.0.1:18080`, and `NO_PROXY` and `no_proxy` set to `localhost,127.0.0.1,::1`. These SHALL be its only proxy variables. It SHALL still refuse host proxy variables and receive no caller variable. Offline and unrestricted engines SHALL receive none. Nested containers SHALL NOT inherit them by default.

#### Scenario: Engine environment in an egress session
- **WHEN** the engine container of an `audited` session is inspected while the launching host has its own `HTTP_PROXY` and `ALL_PROXY`
- **THEN** its environment holds exactly the six fixed proxy settings, no `ALL_PROXY` or `all_proxy`, and no variable forwarded from the caller

#### Scenario: Offline and unrestricted engines
- **WHEN** the engine container of an `offline` or an `unrestricted` session is inspected
- **THEN** it holds no proxy variable

#### Scenario: Engine readiness and session clients
- **WHEN** the launcher waits for the engine of an egress session and a session client uses `CONTAINER_HOST=tcp://127.0.0.1:2375`
- **THEN** both reach the engine directly through the loopback bypass, and the trusted proxy records no request for them

#### Scenario: Nested container default
- **WHEN** a session runs a nested container without proxy options in an egress session
- **THEN** the nested container's environment holds no proxy variable, and traffic between nested containers on a nested network is unchanged

#### Scenario: Build step through the trusted proxy
- **WHEN** a build `RUN` step with `--network=host` in an `audited` session fetches `https://` content from a public host through `http://127.0.0.1:18080`
- **THEN** the fetch goes through the trusted proxy and is recorded, and the documentation states how a build step receives the proxy variables

#### Scenario: Qualified engine environment
- **WHEN** qualification runs the `session-engine` check for a mode
- **THEN** the probe engine holds the fixed proxy settings exactly in `mirror`, `audited` and `provider` mode and none in `offline` mode, and its nested probe container holds no proxy variable
