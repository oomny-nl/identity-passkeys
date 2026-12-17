![Lindevoort · Passkeyherstel](assets/cover.nl.svg)

# Wat als een medewerker een apparaat verliest?

[English](README.md) · [Alle demo’s](https://github.com/oomny-nl/.github/blob/main/profile/README.nl.md)

Een medewerker registreert twee passkeys. De gemeente verwijdert één apparaat. Alleen het overgebleven apparaat kan de vervanging bevestigen.

[Bekijk de samenvatting · 64 s](walkthroughs/identity-passkeys.nl.mp4) · [Lees de stappen](walkthroughs/identity-passkeys.nl.md)

[![De stappen van de lokale proef · identity-passkeys](walkthrough.nl.gif)](walkthroughs/identity-passkeys.nl.mp4)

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

Alle [36 tests](https://github.com/oomny-nl/identity-passkeys/actions/runs/50090999491) slaagden. De standaarddemo gaf de volgende uitkomsten.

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
| Eerste passkey verwijderd, oorspronkelijke browser zonder sessie | 401 |
| Opnieuw aangemeld met de reservesleutel | 200 en exact `C-17` |
| Cookies van de tweede browser gewist | 401 |
| Nieuwe aanmelding met de vervangende passkey | 200 en exact `C-17` |
| Cookies na vervanging gewist | 401 |

De medewerker registreert in twee aparte Chromium-profielen elk één virtuele
passkey. Met de reservesleutel verwijdert de medewerker de verloren sleutel
in Keycloak. Beide browsers krijgen daarna een nieuw WebAuthn-verzoek waarin
alleen de reservesleutel staat. De proef controleert die lijst en meldt de
medewerker aan met de reservesleutel. De verloren sleutel wordt niet opnieuw aangeboden.

De oorspronkelijke registratiesessie kon na het verwijderen van de sleutel nog
worden vernieuwd (HTTP 200). Na expliciet afmelden bij Keycloak (204) mislukte
de volgende poging (400, `invalid_grant`). Deze meting betreft één registratiesessie.
Andere sessies, uitgegeven toegangstokens en bestaande proxycookies vragen aparte controles.

De reservesleutel geeft toestemming voor registratie. De proef koppelt daarna het
virtuele apparaat los en registreert de vervangende passkey op een leeg apparaat.
Keycloak biedt de reservesleutel en de vervangende passkey aan. Alleen het nieuwe
apparaat is aangesloten bij de nieuwe aanmelding voor het archief.

Alleen de eerste registraties gebruiken een gegenereerd wachtwoord. Voor herstel en archieftoegang
vereist Keycloak WebAuthn met gebruikersverificatie. De proef gebruikt HTTP
op de lokale verbinding en opent geen poorten op de host. Compose verwijdert
de omgeving en het volume na afloop. TLS in productie en herstel zonder reservesleutel
vallen buiten deze proef.

## Wat hebben de leveranciers gecontroleerd?

Op 17 december 2026 registreerde Microsoft Entra om 10:38:27 UTC een passkey.
In een nieuwe privésessie accepteerde Entra om 10:43:54 een gesynchroniseerde
passkey. Om 10:43:58 kreeg dezelfde sessie toegang tot Mijn account. Uit de logs
blijkt om welk labaccount het ging. Welke geregistreerde sleutel is gebruikt,
valt er niet uit af te leiden.

Bij een afzonderlijke Okta-proef bevestigde het systeemlog een geslaagde
WebAuthn-controle na een aanmelding met hoog risico. De app controleerde de
handtekening van het ID-token en de MFA-claim.
[Bekijk de Okta MFA-proef](https://github.com/oomny-nl/.github/blob/main/RESULTS.nl.md).

### Herstel zonder reservesleutel

Op 17 december 2026 verwijderden we de enige passkey van een aparte Entra-testgebruiker.
Na de MFA-reset toonde Entra geen bruikbare methoden meer. De tester zag dat de oude
passkey werd geweigerd. Met een Temporary Access Pass registreerde de gebruiker een
vervanger om 14:29:05 UTC. We trokken de herstelsessie in en startten een nieuwe
aanmelding met de passkey. De browser opende Mijn account. Graph bevestigde de aanmelding
om 14:36:39 zonder de gebruikte sleutel te identificeren. Code 50133 betrof de ingetrokken
sessie. Na blokkering en herstelbare verwijdering gaf de actieve directory HTTP 404.

In Okta had het testaccount na de reset geen authenticators meer. Met een tijdelijk
wachtwoord kon de gebruiker één nieuwe passkey in 1Password registreren.
We trokken de sessie in. Na herladen meldde het dashboard dat de sessie was verlopen.

| 17 december 2026 (UTC) | Okta System Log |
| --- | --- |
| 16:53:00 | Okta activeerde de nieuwe passkey van 1Password. |
| 16:53:54 | Okta beëindigde de herstelsessie. |
| 16:54:32 | De MFA-controle met 1Password slaagde. |
| 16:54:34 | De nieuwe sessie gaf toegang tot het Okta-dashboard. |

We deactiveerden het testaccount. De oude passkey werd niet meer aangeboden.
We hebben die sleutel niet opnieuw gebruikt. Hoe Okta op een aanmeldpoging
met de oude sleutel reageert, is dus niet gemeten.

[Bekijk de geschoonde loggegevens](evidence/okta-recovery.json).

Apple Passkeys, Windows Hello en fysieke FIDO2-sleutels vallen buiten deze meting.

IAM 2027 · Trends 4, 5, 7 · [Apache-2.0](LICENSE)
