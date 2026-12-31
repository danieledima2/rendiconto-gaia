# Rendiconto turni GAIA CRI

Ogni ora GitHub entra in GAIA con il tuo account e crea una pagina web protetta da password con:

- **Riepilogo**: un quadrato per ogni anno in CRI (turni, ore e regola dei 6 turni ogni 2 mesi contata dal 1° gennaio, solo di quell'anno) e un quadrato per i corsi fatti, con attestati e scadenze
- **Effettuati**, **Da fare**, **In sospeso** (dallo storico delle richieste)
- **Disponibili**: turni del calendario, con quelli scoperti in evidenza
- **Corsi**: corsi aperti, prima quelli del tuo comitato, poi quelli della regione

## Secrets da impostare (Settings → Secrets and variables → Actions)

| Nome | Cosa contiene |
|---|---|
| `GAIA_EMAIL` | email di accesso a GAIA |
| `GAIA_PASSWORD` | password di GAIA |
| `PASSWORD_PAGINA` | password a tua scelta per aprire la pagina |

Le credenziali non sono mai scritte nel codice. La pagina pubblicata è cifrata (AES-256): senza `PASSWORD_PAGINA` si vede solo la schermata di accesso.

## Impostazioni facoltative

Nel file `.github/workflows/rendiconto.yml`, sotto `env:`, puoi aggiungere:
`COMITATO` (predefinito `Casarano`), `REGIONE` (`puglia`), `SETTIMANE_CALENDARIO` (`4`), `TETTO_ORE_TURNO` (`12`).

## Scadenze dei corsi

Nel file `scadenze_corsi.json` si scrive quanto dura ogni corso, in mesi (`0` = non scade):
`{"corsi": [{"parole": ["nome del corso"], "mesi": 24}]}`

Con `"fine_anno": 0` al posto di `"mesi"` il corso scade il 31/12 dell'anno in cui è stato fatto (`1` = l'anno dopo).

## Lettura di GAIA dal PC

GAIA non risponde ai server esteri di GitHub. Il PC legge GAIA ogni ora quando è acceso, cifra i dati e li invia nel ramo `dati`; GitHub crea la pagina e manda le notifiche. Per prepararlo: `pc/installa.bat`.

## Se GAIA non risponde

L'app riprova 3 volte. Se GAIA resta irraggiungibile, online rimane la pagina precedente; l'email di errore arriva solo dopo 6 aggiornamenti saltati di fila.
