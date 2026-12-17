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

Alle 12 tests slaagden. De standaarddemo gaf de volgende uitkomsten.

```text
01  JA     Eerste passkey geverifieerd.
02  JA     Tweede apparaat gereed.
03  NEE    Verwijderd apparaat geweigerd.
04  NEE    Verwijderd apparaat mag geen vervanging autoriseren.
05  JA     Reserveapparaat bevestigt de registratie.
06  JA     Nieuwe verificatie voor beheer.
```

Met `FORMAT=json make demo` krijg je één JSON-regel per stap. Een onverwachte uitkomst stopt de demo. `make down` verwijdert de lokale demo-omgeving.

## Een bestaand archief beveiligen

Voer `make legacy LANGUAGE=nl` uit met Docker Compose en OpenSSL. NGINX
schermt een fictief archief op een lokale Unix-socket af. OAuth2 Proxy
controleert op verzoek van NGINX de sessie en gebruikt daarvoor Keycloak
en de OIDC-autorisatiecode met PKCE.

| Toestand van de browser | Antwoord van `/archive` |
| --- | --- |
| Anoniem | 401 |
| Passkey geregistreerd, registratiecookies gewist | 401 |
| Aangemeld met de virtuele passkey | 200 en exact `C-17` |
| Browsercookies opnieuw gewist | 401 |

Alleen de registratie gebruikt een gegenereerd wachtwoord. Voor het archief
vereist Keycloak WebAuthn met gebruikersverificatie. De proef gebruikt HTTP
op de lokale verbinding en opent geen poorten op de host. Compose verwijdert
de omgeving en het volume na afloop. Het wissen van cookies test de toestand
van de browser. Intrekking op de server en TLS in productie vallen buiten de proef.

## Wat hebben de leveranciers gecontroleerd?

Op 17 december 2026 registreerde Microsoft Entra om 10:38:27 UTC een passkey.
In een nieuwe privésessie accepteerde Entra om 10:43:54 een gesynchroniseerde
passkey. Om 10:43:58 kreeg dezelfde sessie toegang tot Mijn account. Uit de logs
blijkt om welk labaccount het ging. Welke geregistreerde sleutel is gebruikt,
valt er niet uit af te leiden.

Bij een afzonderlijke Okta-proef bevestigde het systeemlog een geslaagde
WebAuthn-controle na een aanmelding met hoog risico. De app controleerde de
handtekening van het ID-token en de MFA-claim.
[Bekijk de metingen](https://github.com/oomny-nl/identity-2027/blob/main/PLATFORMS.nl.md).

Herstel na apparaatverlies bij beide leveranciers staat nog open. Dat geldt ook
voor Apple Passkeys, Windows Hello en fysieke FIDO2-sleutels.

IAM 2027 · Trends 4, 5, 7 · [Apache-2.0](LICENSE)
