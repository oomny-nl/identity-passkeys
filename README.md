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

All 24 tests passed. The standard demo produced these decisions.

```text
01  ALLOW  First passkey verified.
02  ALLOW  Second device ready.
03  DENY   Removed device refused.
04  DENY   The removed device cannot authorize a replacement.
05  ALLOW  The spare passkey authorizes registration.
06  ALLOW  Fresh verification for administration.
```

Use `FORMAT=json make demo` for one JSON record per step. Unexpected outcomes stop the demo. `make down` removes the disposable lab.

## Protect a legacy archive

Run `make legacy` with Docker Compose and OpenSSL. NGINX protects a synthetic
archive on a private Unix socket. It asks OAuth2 Proxy to check the session.
The proxy uses Keycloak and the OIDC authorization code flow with PKCE.

| Browser state | Response from `/archive` |
| --- | --- |
| Anonymous | 401 |
| Passkey enrolled, registration cookies cleared | 401 |
| Signed in with the virtual passkey | 200 and exactly `C-17` |
| Browser cookies cleared again | 401 |
| First passkey removed, original browser without a session | 401 |
| Fresh sign-in with the spare passkey | 200 and exactly `C-17` |
| Spare browser cookies cleared | 401 |
| Fresh sign-in with the replacement passkey | 200 and exactly `C-17` |
| Replacement browser cookies cleared | 401 |

Two separate Chromium profiles each register a virtual passkey. The caseworker
uses the spare to remove the lost key in Keycloak. Both browsers then receive
a fresh WebAuthn challenge listing only the spare. The test checks the list
before signing in with the spare. It never submits the lost key again.

The original enrollment session still refreshed after key removal (HTTP 200).
After explicit Keycloak logout (204), the next refresh failed (400, `invalid_grant`).
This checks one enrollment session. Other sessions, issued access tokens and
existing proxy cookies need separate checks.

The spare authorizes registration. The lab then disconnects that virtual device,
attaches an empty one and registers the replacement. Keycloak offers the spare and
the replacement. Only the replacement device is connected for the fresh archive login.

Only initial enrollment uses a generated password. Both recovery and archive access require
WebAuthn with user verification. The local lab uses HTTP on loopback and
exposes no host ports. Compose removes the stack and volume on exit.
Production TLS and recovery without a spare are outside this check.

## What did the identity providers verify?

On 17 December 2026, Microsoft Entra recorded a passkey registration at 10:38:27 UTC.
In a new private browser session, Entra accepted a synced passkey at 10:43:54.
The same session reached My Account at 10:43:58. The logs link the events to the
lab account but do not identify which registered key was used.

In a separate Okta test, the System Log recorded a WebAuthn success after a
high-risk sign-in challenge. The app verified the signed ID token and its MFA claim.
[Inspect the provider results](https://github.com/oomny-nl/identity-2027/blob/main/PLATFORMS.md).

### Recovery without a spare key

On 17 December 2026 we removed a separate Entra test user's only passkey.
After an MFA reset, Entra listed no usable methods. The tester observed the old
passkey being rejected. A Temporary Access Pass let the user register a replacement
at 14:29:05 UTC. We revoked the recovery session and started a new passkey sign-in.
The browser opened My Account. Graph recorded a successful sign-in at 14:36:39
without identifying the credential. Code 50133 referred to the revoked session.
After we disabled and soft-deleted the account, the active directory returned HTTP 404.

Okta confirmed the reset of the only passkey and the revocation of sessions.
Reloading the dashboard prompted for sign-in. Rejection of the old key and a fresh
sign-in with a replacement remain unverified in Okta.

The test did not cover Apple Passkeys, Windows Hello or physical FIDO2 keys.

IAM 2027 · Trends 4, 5, 7 · [Apache-2.0](LICENSE)
