# Proposal

## Why

Oggi `c4a` sa estrarre una singola pagina (`c4a fetch <url>`) o stampare le ultime N email non lette (`c4a gmail fetch`), ma ogni comando è manuale, isolato e senza memoria di ciò che è già stato scaricato. L'utente vuole censire in un file di configurazione tutte le sorgenti da monitorare (siti web con una pagina indice specifica, caselle di posta Gmail, feed RSS/Atom), poter estendere facilmente il modulo a nuove tipologie di sorgente (es. X, YouTube, API) e lanciare un unico comando CLI batch che scarichi solo i contenuti nuovi rispetto all'ultima esecuzione (watermark), salvandoli in locale come file markdown.

## What Changes

- Nuovo file di configurazione `sources.toml` (shipped default + override in `~/.c4a/sources.toml`, distinto da `sites.toml` che definisce il login per host) per censire le sorgenti da monitorare.
- Modulo `src/c4a/sources.py` con architettura estendibile a registro (`SOURCES[type]`): ogni tipologia implementa un contratto uniforme e riceve la propria configurazione e il proprio watermark.
- Tre tipologie di sorgente incluse:
  - `web`: interroga una pagina indice specifica (`url`), ne estrae i link agli articoli, filtra quelli già scaricati (tramite watermark/ledger) e scarica i singoli articoli nuovi in markdown con Crawl4AI.
  - `gmail`: interroga `gog` con una query specifica (es. `is:unread in:inbox`) combinata col watermark temporale dell'ultima esecuzione (`after:<epoch>`), e salva il corpo markdown delle email non lette arrivate dopo il watermark.
  - `rss`: scarica un feed RSS/Atom (`url`), seleziona le entry nuove rispetto al watermark/ledger e scarica gli articoli linkati in markdown con Crawl4AI.
- Gestione del **watermark** e deduplica persistita in `~/.c4a/` (`state.json` per i watermark `last_run` per sorgente + `ledger.jsonl` append-only per le chiavi già acquisite `gmail:<id>` e `url:<canonica>`).
- Storage locale dei documenti scaricati come file markdown in `~/.c4a/library/<sorgente>/<YYYY-MM-DD>-<slug>.md`.
- Nuovo comando CLI `c4a sync` (con opzione `--source <name>` per filtrare e `--url <url>` per URL manuali extra) che esegue lo scaricamento in batch, aggiorna i watermark e riporta l'esito.
- Estensione di `core.py` con acquisizione multipla raggruppata per sito (`fetch_many`, un crawler per sito con concorrenza controllata).
- Estensione di `gmail.py` per supportare query con watermark (`after:<epoch>`), selezione account esplicita e restituzione strutturata delle email, mantenendo invariato `c4a gmail fetch`.
- Nessuna **BREAKING** per i comandi esistenti (`c4a login`, `c4a fetch`, `c4a gmail fetch`).

## Capabilities

### New Capabilities

- `digest-intake`: censimento sorgenti estendibile (`sources.toml` + registro tipi), scoperta incrementale con watermark per `web` (pagina indice -> articoli), `gmail` (email non lette dal watermark -> corpo markdown) e `rss` (feed -> articoli), deduplica e salvataggio markdown locale.
- `digest-run`: semantica dell'esecuzione batch end-to-end (`c4a sync`), isolamento dei fallimenti per sorgente e per documento, limiti di concorrenza/cap e aggiornamento del watermark.

### Modified Capabilities

- `gmail-fetch`: aggiunge il supporto a query con watermark temporale, account esplicito e ritorno di elementi strutturati (corpo markdown + metadati) oltre al comando esistente.
- `cli-interface`: aggiunge il comando batch `c4a sync`.

## Impact

- Codice nuovo: `src/c4a/sources.py`, `src/c4a/store.py`, `src/c4a/sync.py`, `src/c4a/sources.toml`.
- Codice modificato: `src/c4a/cli.py` (comando `sync`), `src/c4a/gmail.py` (fetch incrementale con watermark), `src/c4a/core.py` (`fetch_many` raggruppato per sito).
- Dipendenze Python: nessuna nuova (RSS con `xml.etree` stdlib, link HTML con `html.parser` stdlib).
- Stato locale in `~/.c4a/`: `sources.toml` (opzionale), `state.json` (watermarks), `ledger.jsonl` (chiavi viste), `library/<sorgente>/` (file `.md`). Niente in git.
