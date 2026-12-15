![Lindevoort · Passkey recovery](assets/cover.en.svg)

# What if a caseworker loses a device?

[Nederlands](README.nl.md) · [All demos](https://github.com/oomny-nl/identity-2027)

A caseworker registers two passkeys. The municipality removes one device. Only the remaining device can confirm registration of a replacement.

[Watch the summary · 64 s](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-passkeys.en.mp4) · [Read the transcript](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-passkeys.en.json)

![Local outcomes in order · identity-passkeys](walkthrough.en.gif)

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

The local run passed 5 tests and produced these decisions.

```text
01  ALLOW  First passkey verified.
02  ALLOW  Second device ready.
03  DENY   Removed device refused.
04  DENY   The removed device cannot authorize a replacement.
05  ALLOW  The spare passkey authorizes registration.
06  ALLOW  Fresh verification for administration.
```

Use `FORMAT=json make demo` for one JSON record per step. Unexpected outcomes stop the demo. `make down` removes the disposable lab.

## Untested integrations

Keycloak, Entra ID, Okta, NGINX, OAuth2 Proxy, Apple Passkeys, Windows Hello, hardware FIDO2.

IAM 2027 · Trends 4, 5, 7 · [Apache-2.0](LICENSE)
