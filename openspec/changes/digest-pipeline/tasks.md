# Tasks

## 1. Storage, Watermark e Ledger (`store.py`)

- [x] 1.1 Creare `src/c4a/store.py` con `normalize_url` (rimozione `utm_*`, `fbclid`, `gclid`, fragment, host lowercase); verificare con test unitari in `tests/test_store.py`
- [x] 1.2 Aggiungere in `store.py` la gestione del ledger append-only (`~/.c4a/ledger.jsonl`) e dei watermark per sorgente (`~/.c4a/state.json`: lettura/scrittura `watermark` epoch); verificare con test su directory temporanea
- [x] 1.3 Aggiungere in `store.py` il salvataggio dei documenti markdown in `~/.c4a/library/<source>/<YYYY-MM-DD>-<slug>.md` con scrittura contemporanea nel ledger; verificare con test che chiavi già presenti non vengano duplicate

## 2. Acquisizione Batch Web (`core.py` e `gmail.py`)

- [x] 2.1 Aggiungere `fetch_many(urls, sites, concurrency=4)` in `src/c4a/core.py` che raggruppa gli URL per sito, usa un crawler per gruppo con semaforo e tenta il re-login una volta per sito se necessario; verificare con test unitari in `tests/test_core.py`
- [x] 2.2 Estendere `src/c4a/gmail.py` con `fetch_messages(query, after_ts=None, max_items=10, account=None, skip_ids=())` che restituisce una lista di dizionari/oggetti `{id, subject, sender, date, markdown}` mantenendo `fetch_unread(n)` invariato; verificare con test in `tests/test_gmail.py`

## 3. Modulo Sorgenti Estendibile (`sources.py` e `sources.toml`)

- [x] 3.1 Creare `src/c4a/sources.py` con `Source` dataclass, il registro estendibile `SOURCES` (`register_source`) e il loader `load_sources()` che unisce `src/c4a/sources.toml` e `~/.c4a/sources.toml` sollevando `ConfigError` su tipi sconosciuti o campi mancanti; verificare con test in `tests/test_sources.py`
- [x] 3.2 Implementare l'handler per il tipo `gmail` (usa query della sorgente + watermark `after:<ts>`, salva il corpo markdown delle email nuove e restituisce il nuovo watermark); verificare con test
- [x] 3.3 Implementare l'handler per il tipo `web` (scarica la pagina indice `url`, estrae i link `<a href>`, applica `link_pattern`, filtra col ledger e scarica gli articoli nuovi con `fetch_many`); verificare con test
- [x] 3.4 Implementare l'handler per il tipo `rss` (scarica e parsa RSS 2.0 / Atom con `xml.etree.ElementTree`, filtra per watermark/ledger e scarica gli articoli nuovi con `fetch_many`); verificare con test
- [x] 3.5 Creare `src/c4a/sources.toml` con le sorgenti di default (`hn`, `economist`, `inbox`)

## 4. Orchestrazione e Comando CLI (`sync.py` e `cli.py`)

- [x] 4.1 Creare `src/c4a/sync.py` che esegue le sorgenti selezionate (più eventuali `--url` manuali), isola i fallimenti per sorgente/documento, salva i markdown e aggiorna il watermark in `state.json` solo per le sorgenti riuscite; verificare con test in `tests/test_sync.py`
- [x] 4.2 Aggiungere il comando `c4a sync [--source NAME]... [--url URL]...` in `src/c4a/cli.py` con gestione `ConfigError` ed exit code; verificare con test CLI in `tests/test_cli.py`
- [x] 4.3 Aggiornare `AGENTS.md` e `README.md` con la documentazione di `sources.toml`, watermark e `c4a sync`, ed eseguire l'intera suite `uv run pytest tests -q`
