# Design

## Context

c4a è un CLI Typer per URL autenticati → markdown via Crawl4AI. La pipeline esistente (`core.fetch`) entra in un browser headless con uno storage state salvato da `login`. Gmail non entra in quel pattern: SPA con anti-bot aggressivo, e ci serve struttura (Subject/Date/Body) non testo appiattito.

`gog` (https://gogcli.sh/) è un binario Go singolo che espone tutta la Google Workspace API con output JSON stabile, OAuth gestito, e un flag `--sanitize-content` pensato per agent. c4a lo invoca via subprocess.

## Goals / Non-Goals

**Goals:**
- `c4a gmail fetch --last N` stampa markdown su stdout con oggetto, data, corpo per le ultime N email non lette in inbox.
- Read-only: non marca come lette, non modifica stato remoto.
- Errori (gog mancante, non autenticato, API error) escono su stderr con exit 1, pattern identico a `cli._die`.

**Non-Goals:**
- Allegati, thread espansi, filtri oltre a `is:unread in:inbox`.
- Multi-account: usiamo l'account di default di `gog`.
- Conversione HTML→markdown ricca (link/grassetto). `--sanitize-content` ritorna testo plain; va bene.
- Scheduling: il comando è manuale, nessun cron integrato.

## Decisions

### D1: subprocess su `gog` invece di Gmail API Python

Gmail API via `google-api-python-client` richiederebbe 3 dip nuove + OAuth flow (~150 righe: consent, token refresh, scope) + parsing MIME. `gog` risolve tutto con un binario e un `--json` stabile. Zero dip Python nuove.

Alternativa scartata: Crawl4AI su mail.google.com → anti-bot, SPA pesante, output non strutturato.

### D2: query Gmail `is:unread in:inbox`, N=10 default

Spec utente: ultime N non lette inbox. Query Gmail nativa, nessun filtro lato client.

### D3: per ogni message id, `gog gmail get <id> --sanitize-content --json`

`search` ritorna metadati (id, subject, from, date, snippet). `get` ritorna il corpo sanitizzato. N+1 chiamate ma N è piccolo (default 10), ponytail: niente batch finché non misuriamo.

### D4: formato markdown

Per ogni email:
```
# <Subject>

**From:** <From>
**Date:** <Date>

<body plain text>

---
```
Separatori `---` tra email. Nessun titolo di documento: l'output è pensato per essere concatenato/pipato.

### D5: modulo `src/c4a/gmail.py` separato da `core.py`

`core.py` è specifico per Crawl4AI/browser. Gmail non condivide nulla con quel path. `cli.py` aggiunge un sub-Typer `gmail` con comando `fetch`. Errori in `gmail.py` sollevano `ConfigError` (riusato da `sites.py`) o `RuntimeError`; `cli.py` mappa a exit 1 come già fa.

### D6: nessuna configurazione in `sites.toml`

Gmail non è un "site" nel senso di c4a (non c'è login via browser). Config di `gog` vive nella sua home (`GOG_HOME`).

### D7: password del keyring gog da `pass`

`gog` cifra i token OAuth con un keyring il cui password legge da `GOG_KEYRING_PASSWORD`. Sorgente di verità: `pass show gog/keyring`. Il wrapper risolve la variabile prima di ogni invocazione di `gog`:

1. Se `GOG_KEYRING_PASSWORD` è già nell'ambiente → usarla così com'è.
2. Altrimenti eseguire `pass show gog/keyring`, prendere la **prima riga** dell'output, e passarla solo nell'env del subprocess `gog`.
3. Se `pass` manca, l'entry non esiste, o `pass` è bloccato (gpg locked) → errore chiaro su stderr, exit 1.

La password non viene mai stampata, loggata, né scritta su disco: esiste solo nella env del subprocess figlio.

Alternativa scartata: richiedere all'utente di esportare la variabile a mano nella shell → dimenticanza frequente, e il comando fallirebbe in modo opaco. Il wrapper lo fa per lui.

## Risks / Trade-offs

- [gog non installato o non nel PATH] → check `shutil.which("gog")` all'avvio del comando, errore chiaro con link install.
- [gog non autenticato] → `gog` esce non-zero, propaghiamo stderr e suggeriamo `gog auth`.
- [API rate limit su N grande] → ponytail: non gestito finché non si manifesta; N default 10 è sicuro.
- [Email con corpo solo HTML e nessun testo plain] → `--sanitize-content` di gog già converte; se manca il corpo, stampiamo snippet dal search.
- [`pass` non installato, entry `gog/keyring` assente, o gpg locked in non-interactive] → errore chiaro che nomina il passo mancante (`pass show gog/keyring`), exit 1; nessuna password nel messaggio.

## Migration Plan

Nessuna migrazione: feature nuova, opt-in. Rollback = rimuovere sub-Typer `gmail`.

## Open Questions

(nessuna)
