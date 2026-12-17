# Wat als een medewerker een apparaat verliest?

[Terug naar de demo](../README.nl.md) · [Opname · 64 s](identity-passkeys.nl.mp4)

Lindevoort   /   Lokale test · fictieve casus · vertraagde weergave

| Stap | Gebeurtenis | Uitkomst | Detail |
| --- | --- | --- | --- |
| 1 | Eerste passkey geverifieerd. | JA | `medewerker 7 / dossierportaal / aanmelden` |
| 2 | Tweede apparaat gereed. | JA | `medewerker 7 / dossierportaal / reservetoestel registreren` |
| 3 | Verwijderd apparaat geweigerd. | NEE | `medewerker 7 / dossierportaal / verloren toestel` |
| 4 | Verwijderd apparaat mag geen vervanging autoriseren. | NEE | `medewerker 7 / dossierportaal / herstel aanvragen` |
| 5 | Reserveapparaat bevestigt de registratie. | JA | `medewerker 7 / dossierportaal / herstel bevestigen` |
| 6 | Nieuwe verificatie voor beheer. | JA | `medewerker 7 / dossierportaal / extra verificatie` |
