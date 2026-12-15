# A lost device and a spare passkey

[Nederlands](README.nl.md)

A caseworker registers two passkeys. The municipality removes one device. Only the remaining device can confirm replacement enrolment.

## Run the case

```sh
make demo
make test
make down
```

Requires Docker Compose and Make. The first build downloads images and packages. Every case uses synthetic data.

## Architecture and limits

```mermaid
flowchart LR
    A["Chromium"] --> B["WebAuthn"] --> C["Python verifier"] --> D["active credentials"]
```

Chromium uses three isolated virtual authenticators. The browser performs real WebAuthn ceremonies. Initial identity proofing is assumed. The administrative action requests fresh user verification. Physical devices and loss of all factors are outside this run.

## Local test results

The local run passed 4 tests and produced these decisions.

```text
01  ALLOW  First passkey verified.
02  ALLOW  Second device ready.
03  DENY   Removed device refused.
04  DENY   Removed device cannot authorise replacement.
05  ALLOW  Spare authorises enrolment.
06  ALLOW  Fresh verification for administration.
```

Use `FORMAT=json make demo` for one JSON record per step. Unexpected outcomes stop the demo. `make down` removes the disposable lab.

## Untested integrations

Keycloak, Entra ID, Okta, NGINX, OAuth2 Proxy, Apple Passkeys, Windows Hello, hardware FIDO2.

IAM 2027 · Trends 4, 5, 7 · [Apache-2.0](LICENSE)
