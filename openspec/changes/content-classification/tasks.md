# Tasks

## 1. Configurazione e Storage (`sources.toml`, `sources.py`, `store.py`)

- [x] 1.1 Aggiungere `[classify]` (`model = "typesafe/jev-1.14"`, `concurrency = 8`, `max_chars = 3500`) in `src/c4a/sources.toml`, ignorare la sezione riservata `"classify"` in `sources._parse` e verificare con `pytest tests/test_sources.py`.
- [x] 1.2 Aggiungere in `src/c4a/store.py` le funzioni per leggere i record completi di `ledger.jsonl` (`load_ledger_entries`) e leggere/salvare `classifications.jsonl` deduplicato per `key` (`load_classifications`, `save_classifications`), verificando con test in `tests/test_store.py`.

## 2. Modulo di Classificazione (`src/c4a/classify.py`)

- [x] 2.1 Implementare `load_classify_config` e la pulizia/troncamento in-memory del markdown (rimozione URL da link `[text](url)` e troncamento a `max_chars`), verificando con unit test in `tests/test_classify.py`.
- [x] 2.2 Implementare la chiamata batch asincrona OpenRouter (`classify_all`), validazione della tassonomia (`topic`, `reading_type`, `priority`, `tags`, `summary`), gestione incrementale vs `reclassify=True` e formattazione del report raggruppato per priorità e per topic, verificando con unit test mockati in `tests/test_classify.py`.

## 3. Comando CLI (`src/c4a/cli.py`)

- [x] 3.1 Aggiungere il comando `c4a classify` (`--source`, `--reclassify`, `--model`) in `src/c4a/cli.py`, aggiornare `AGENTS.md` e verificare con test CLI in `tests/test_cli.py` e l'intera suite `uv run python -m pytest tests -q`.
