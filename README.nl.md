![Lindevoort · Passkeyherstel](assets/cover.nl.svg)

# Wat als een medewerker een apparaat verliest?

[English](README.md) · [Alle demo’s](https://github.com/oomny-nl/identity-2027/blob/main/README.nl.md)

Een medewerker registreert twee passkeys. De gemeente verwijdert één apparaat. Alleen het overgebleven apparaat kan de vervanging bevestigen.

[Bekijk de samenvatting · 64 s](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-passkeys.nl.mp4) · [Lees de stappen](https://github.com/oomny-nl/identity-2027/blob/main/walkthroughs/identity-passkeys.nl.json)

![De stappen van de lokale proef · identity-passkeys](walkthrough.nl.gif)

## Zelf uitvoeren

```sh
make demo LANGUAGE=nl
make test
make down
```

Vereist Docker Compose en Make. De eerste build downloadt images en pakketten. Alle scenario’s gebruiken fictieve gegevens.

## Architectuur en grenzen

```mermaid
flowchart LR
    A["Chromium"] --> B["WebAuthn"] --> C["Python-verificatie"] --> D["actieve registraties"]
```

Chromium gebruikt drie afzonderlijke virtuele authenticators. De browser voert echte WebAuthn-registraties en aanmeldingen uit. De eerste identiteitscontrole is verondersteld. De beheeractie vraagt opnieuw verificatie. Fysieke apparaten en verlies van alle factoren vallen buiten deze proef.

## Lokale testresultaten

De lokale run leverde 5 geslaagde tests en de volgende uitkomsten op.

```text
01  JA     Eerste passkey geverifieerd.
02  JA     Tweede apparaat gereed.
03  NEE    Verwijderd apparaat geweigerd.
04  NEE    Verwijderd apparaat mag geen vervanging autoriseren.
05  JA     Reserveapparaat bevestigt de registratie.
06  JA     Nieuwe verificatie voor beheer.
```

Met `FORMAT=json make demo` krijg je één JSON-regel per stap. Een onverwachte uitkomst stopt de demo. `make down` verwijdert de lokale demo-omgeving.

## Nog niet gevalideerd

Keycloak, Entra ID, Okta, NGINX, OAuth2 Proxy, Apple Passkeys, Windows Hello, hardware FIDO2.

IAM 2027 · Trends 4, 5, 7 · [Apache-2.0](LICENSE)
