# Proposal

## Why

Attualmente i link/URL presenti nel testo delle email e degli articoli estratti vengono rimossi o persi: in Gmail il flag `--sanitize-content` di `gog gmail get` sostituisce tutti gli URL HTTP(S) con `[url removed]`, mentre negli articoli web/RSS il `PruningContentFilter` di Crawl4AI penalizza la densità di link ed elimina i tag `<a>` non immersi in testo fratello diretto. Mantenere i link come `[testo](url)` nel markdown salvato è indispensabile per consultare le fonti citate nelle newsletter e negli articoli.

## What Changes

- Rimozione del flag `--sanitize-content` dalla chiamata `gog gmail get` in `src/c4a/gmail.py` e conversione del corpo email (HTML o plain text) in markdown preservando i link `[testo](url)` e gli URL in chiaro.
- Configurazione di `PruningContentFilter` in `src/c4a/core.py` con `preserve_tags=["a"]` e `metric_config["link_density"] = False` così da mantenere il filtro anti-boilerplate senza mai scartare i tag `<a>` o i blocchi/liste di link nel corpo degli articoli.

## Capabilities

### New Capabilities

### Modified Capabilities
- `gmail-fetch`: Il corpo markdown di ogni email mantiene gli URL e converte i link HTML `<a href="...">` in link markdown `[testo](url)` anziché rimuoverli con `--sanitize-content`.
- `authenticated-page-extraction`: L'estrazione markdown degli articoli tramite filtro di pruning preserva tutti i link del contenuto principale come `[testo](url)` senza eliminare tag `<a>` standalone o liste di link.

## Impact

- `src/c4a/gmail.py`: `fetch_messages` non passa più `--sanitize-content` a `gog gmail get` e converte eventuale HTML del messaggio in markdown mantenendo i link.
- `src/c4a/core.py`: `_run_cfg` configura `PruningContentFilter(preserve_tags=["a"])` con `link_density` disabilitata.
- `tests/test_gmail.py` e `tests/test_core.py`: aggiornamento e aggiunta test per verificare la conservazione dei link in email e articoli.
