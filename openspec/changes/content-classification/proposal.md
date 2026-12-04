# Proposal

## Why

Dopo l'acquisizione batch con `c4a sync`, la libreria locale (`~/.c4a/library/` + `~/.c4a/ledger.jsonl`) accumula decine di documenti grezzi (articoli tecnici, newsletter multi-link, pezzi d'opinione, ma anche email promozionali o pagine indice/servizio). Serve uno step dedicato nella pipeline (`c4a classify`) che interroghi un modello fast/System-1 via OpenRouter (default `typesafe/jev-1.14`) per classificare ciascun documento per tema (`topic`), tipologia di lettura (`reading_type`) e priorità (`priority`), salvando i risultati in `~/.c4a/classifications.jsonl` e producendo un raggruppamento per priorità e per tema.

## What Changes

- Sezione di configurazione `[classify]` in `src/c4a/sources.toml` (con override opzionale in `~/.c4a/sources.toml`) con modello di default `typesafe/jev-1.14`, concorrenza e limite caratteri.
- Nuovo modulo `src/c4a/classify.py` che:
  - legge le voci da `~/.c4a/ledger.jsonl` e i relativi file markdown da `~/.c4a/library/`;
  - processa di default solo i documenti non ancora presenti in `~/.c4a/classifications.jsonl` (o tutti con `--reclassify`);
  - pulisce in memoria il markdown (rimuovendo URL di tracking chilometrici dai link) e lo tronca prima di inviarlo al modello via OpenRouter (`OPENROUTER_API_KEY`);
  - valida l'output JSON sulla tassonomia chiusa (`topic`, `reading_type`, `priority`, più `tags` e `summary`).
- Persistenza dei risultati in `~/.c4a/classifications.jsonl` (separato da `ledger.jsonl`, una riga per `key`), con funzioni di lettura/scrittura in `src/c4a/store.py`.
- Nuovo comando CLI `c4a classify` (con opzioni `--source`, `--reclassify`, `--model`) che classifica i documenti e stampa su stdout il riepilogo raggruppato per priorità e per tema.
- Nessuna modifica al comportamento di `c4a sync`, `c4a fetch`, `c4a login`, `c4a gmail fetch`.

## Capabilities

### New Capabilities

- `content-classification`: classificazione batch dei documenti scaricati tramite modello System-1 su OpenRouter (`typesafe/jev-1.14`), pulizia in-memory del testo, tassonomia chiusa (`topic`, `reading_type`, `priority`, `tags`, `summary`), persistenza deduplicata per `key` in `~/.c4a/classifications.jsonl` e vista raggruppata per tema e priorità.

### Modified Capabilities

- `cli-interface`: aggiunge il comando `c4a classify` con opzioni `--source`, `--reclassify` e `--model`.

## Impact

- Codice nuovo: `src/c4a/classify.py`.
- Codice modificato: `src/c4a/sources.toml` (sezione `[classify]`), `src/c4a/sources.py` (lettura config `[classify]` ignorandola come sorgente di sync), `src/c4a/store.py` (lettura righe ledger + lettura/salvataggio `classifications.jsonl`), `src/c4a/cli.py` (comando `classify`).
- Dipendenze: nessuna nuova (`openai` SDK già presente per OpenRouter).
- Stato locale in `~/.c4a/`: nuovo file `classifications.jsonl`.
