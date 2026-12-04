# Design

## Context

`c4a` dispone già di:
- `core.py`: `fetch(url, sites)` e `login(...)` su Crawl4AI 0.9.6 con profili persistenti per sito.
- `gmail.py`: `fetch_unread(n) -> str` tramite il binario `gog`.
- `sites.py`: caricamento di `sites.toml` (credenziali e selettori di login per host) e `STATE_DIR = ~/.c4a`.

Manca uno strato per censire le sorgenti da monitorare (siti web, caselle Gmail, feed RSS, e in futuro API, X, YouTube), tenere traccia di un watermark per ciascuna sorgente ed eseguire lo scaricamento batch in locale tramite CLI.

## Goals / Non-Goals

**Goals:**
- Censire le sorgenti in un file dichiarativo `sources.toml` separato da `sites.toml`.
- Rendere il modulo sorgenti facilmente estendibile a nuove sorgenti della stessa tipologia (solo config) e a nuove tipologie (registro handler in codice).
- Permettere a ogni sorgente di interrogare una pagina/query specifica usando un watermark persistito tra le esecuzioni.
- Esporre un comando CLI batch (`c4a sync`) che scarica i nuovi documenti in `~/.c4a/library/<sorgente>/` e aggiorna il watermark.

**Non-Goals:**
- Nessun triage LLM o invio di notifiche email in questo change.
- Nessun demone o scheduler interno (cron/systemd restano esterni).
- Nessun database: file markdown su disco + JSON/JSONL in `~/.c4a/`.
- Nessun cambio al comportamento di `c4a login`, `c4a fetch`, `c4a gmail fetch`.

## Decisions

### D1 - Architettura e moduli

```
src/c4a/
  cli.py          + comando `c4a sync`
  core.py         + fetch_many() raggruppato per sito
  gmail.py        + fetch_since() con watermark e account
  sources.py      NEW  SourceConfig, registro SOURCES, handler web / gmail / rss
  store.py        NEW  watermark (state.json), ledger (ledger.jsonl), salvataggio .md
  sync.py         NEW  orchestrazione batch
  sources.toml    NEW  sorgenti di default
```

### D2 - Registro estendibile delle tipologie di sorgente

```
                    +-----------------------+
                    |     sources.toml      |
                    +-----------+-----------+
                                |
                                v
                    +-----------------------+
                    |   SOURCES[cfg.type]   |
                    +-----------+-----------+
          +---------------------+---------------------+
          |                     |                     |
          v                     v                     v
    +-----------+         +-----------+         +-----------+
    |   "web"   |         |  "gmail"  |         |   "rss"   | ... domani: "x", "youtube", "api"
    +-----------+         +-----------+         +-----------+
```

Ogni tipologia registrata in `SOURCES` rispetta un protocollo semplice:
- **Validazione config**: verifica i campi richiesti dal tipo (es. `url` per `web` e `rss`, `query` per `gmail`).
- **Esecuzione**: dato `(cfg, watermark, ledger, sites)` produce una lista di `Candidate` (oppure `Item` già completi di testo come nel caso di `gmail`) e il nuovo watermark.

Aggiungere una nuova sorgente di un tipo esistente = aggiungere una sezione `[<nome>]` in `sources.toml`.
Aggiungere una nuova tipologia = scrivere una funzione/classe handler e registrarla con `@register_source("<tipo>")`.

### D3 - Formato `sources.toml`

`sources.toml` (shipped default in `src/c4a/sources.toml`, override per-sorgente in `~/.c4a/sources.toml`, stesso pattern di `sites.toml`):

```toml
[hn]
type = "web"
url = "https://news.ycombinator.com/news"
link_pattern = "^https?://"

[economist]
type = "web"
url = "https://www.economist.com/weeklyedition"
link_pattern = "^https://www\\.economist\\.com/.+/\\d{4}/\\d{2}/\\d{2}/"

[inbox]
type = "gmail"
query = "is:unread in:inbox"
# account = "me@example.com"  # opzionale

[stratechery]
type = "rss"
url = "https://stratechery.com/feed/"
```

Opzioni globali o di CLI: `max_items` per sorgente/run (default 40), `concurrency` (default 4).

### D4 - Semantica delle 3 tipologie e del Watermark

1. **`gmail` (Corpo delle email non lette dal watermark)**:
   - Configurazione: `query` (default `"is:unread in:inbox"`), `account` (opzionale), `max_items` (default 20).
   - Watermark: timestamp epoch (`last_run_ts`) salvato in `~/.c4a/state.json` sotto la chiave della sorgente.
   - Esecuzione: costruisce la query `f"{cfg.query} after:{watermark_ts}"` (se `watermark_ts` esiste), cerca i thread con `gog gmail search ... --json`, salta eventuali `gmail:<thread_id>` già nel ledger, scarica il messaggio con `gog gmail get <id> --sanitize-content --json`, formatta il corpo in markdown (come `c4a gmail fetch`) e lo salva direttamente in `~/.c4a/library/<sorgente>/`.
   - Aggiorna il watermark al timestamp di inizio run solo se la ricerca Gmail ha avuto successo.

2. **`web` (Pagina indice -> Articoli)**:
   - Configurazione: `url` (la pagina indice specifica da interrogare), `link_pattern` (regex opzionale per filtrare i link agli articoli; default: link HTTP(S) sullo stesso host o tutti i link dell'indice).
   - Esecuzione:
     1. Scarica la pagina indice `cfg.url` tramite Crawl4AI (usando la sessione autenticata di `sites.toml` se il dominio corrisponde).
     2. Estrae i link `<a href="...">` dalla pagina (risolvendo URL relativi con `urllib.parse.urljoin`).
     3. Filtra i link con `link_pattern` (se presente), normalizza le URL (via `utm_*`, `fbclid`, `gclid`, fragment) e scarta le chiavi `url:<canonica>` già presenti nel ledger.
     4. Scarica in batch gli articoli nuovi con `core.fetch_many` e li salva in `~/.c4a/library/<sorgente>/`.
   - Watermark: `last_run` in `state.json` + set di URL già acquisite nel `ledger.jsonl`.

3. **`rss` (Feed RSS/Atom -> Articoli)**:
   - Configurazione: `url` (URL del feed XML).
   - Esecuzione:
     1. Scarica l'XML del feed (`urllib.request` stdlib) e lo parsa con `xml.etree.ElementTree` (supporto RSS 2.0 `<item>` e Atom `<entry>`).
     2. Filtra le entry per data di pubblicazione (`> watermark` se presente e parsabile) e per chiave `url:<canonica>` non presente nel ledger.
     3. Scarica gli articoli nuovi in batch con `core.fetch_many` e li salva in `~/.c4a/library/<sorgente>/`.
   - Watermark: timestamp dell'esecuzione in `state.json` + URL nel `ledger.jsonl`.

### D5 - Watermark (`state.json`) + Deduplica (`ledger.jsonl`)

Due strutture complementari in `~/.c4a/`:
- `state.json`: dizionario `{ "<source_name>": { "watermark": 1732960000, "updated_at": "2026-11-30T..." } }`. Permette a sorgenti temporali (come Gmail con `after:<epoch>` o RSS o future API) di chiedere alla fonte solo i dati successivi all'ultima run.
- `ledger.jsonl`: file append-only, una riga JSON per elemento acquisito con successo (`{"key": "url:..." | "gmail:...", "source": "...", "path": "...", "ts": "..."}`). Garantisce che:
  - per sorgenti `web` (dove la pagina indice non ha un parametro `after:`), gli articoli già scaricati nelle run precedenti vengano saltati senza ri-scaricarli;
  - se una run si interrompe a metà, i documenti già scritti non vengano riscaricati e il watermark di sorgente avanzi solo a completamento della sorgente.

### D6 - Acquisizione batch per sito (`core.fetch_many`)

`storage_state` e i profili browser sono per-sito. `fetch_many(urls, sites, concurrency=4)` raggruppa gli URL per `Site` (tramite `site_for`), apre un solo `AsyncWebCrawler` per gruppo e limita i fetch concorrenti con `asyncio.Semaphore(concurrency)`. Se una sessione risulta scaduta (`logged_out_or_paywalled`), tenta il re-login una sola volta per sito e riprova gli URL di quel sito.

## Risks / Trade-offs

- [Pagine indice web con molti link di navigazione/footer] -> opzione `link_pattern` (regex) nella config della sorgente `web` per selezionare solo gli URL che corrispondono al pattern degli articoli, più deduplica automatica tramite ledger.
- [Crawl4AI pesante su molti URL] -> `max_items` per sorgente (default 20) e `concurrency` (default 4).
- [Una sorgente fallisce (es. Economist bloccato da DataDome o feed offline)] -> l'errore viene stampato su stderr, il watermark di quella sorgente non avanza, e `c4a sync` prosegue con le altre sorgenti.
