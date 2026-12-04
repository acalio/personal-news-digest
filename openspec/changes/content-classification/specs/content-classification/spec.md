# Spec Delta

## Purpose

Classifica i documenti scaricati nella libreria locale tramite un modello System-1 su OpenRouter, assegnando tema, tipologia di lettura e priorità, salvando i risultati in `classifications.jsonl` e raggruppandoli per tema e priorità.

## ADDED Requirements

### Requirement: Configurazione del classificatore in sources.toml
Il sistema SHALL caricare la configurazione `[classify]` da `src/c4a/sources.toml` con override opzionale in `~/.c4a/sources.toml`, usando `typesafe/jev-1.14` come modello di default e leggendo la chiave API da `OPENROUTER_API_KEY`. La sezione `[classify]` MUST essere ignorata dal caricamento delle sorgenti di `c4a sync`.

#### Scenario: Modello di default
- **WHEN** l'utente non specifica alcun override per `[classify]`
- **THEN** il sistema usa `model = "typesafe/jev-1.14"`

#### Scenario: Ignorata da sync
- **WHEN** `sources.toml` contiene la sezione `[classify]` e viene chiamato `load_sources()`
- **THEN** `[classify]` non viene interpretata come sorgente di acquisizione e non genera errori di validazione

#### Scenario: Chiave API mancante
- **WHEN** viene avviata la classificazione senza `OPENROUTER_API_KEY` nell'ambiente
- **THEN** il sistema solleva un errore di configurazione con messaggio `missing env vars: OPENROUTER_API_KEY`

### Requirement: Classificazione con tassonomia chiusa
Il sistema SHALL classificare ogni documento tramite OpenRouter producendo un oggetto con `topic` (`gen_ai`, `data_science_eng`, `software_eng`, `tech_business`, `geopolitics_econ`, `science_hardware`, `culture_misc`, `noise`), `reading_type` (`deep_dive`, `brief`, `roundup`, `essay`, `repo_tool`, `skip`), `priority` (`high`, `medium`, `low`, `skip`), `tags` (lista di stringhe) e `summary` (stringa).

#### Scenario: Risposta JSON valida dal modello
- **WHEN** il modello restituisce un JSON valido per un documento del ledger
- **THEN** il sistema estrae `topic`, `reading_type`, `priority`, `tags` e `summary` validati rispetto alla tassonomia

#### Scenario: Pulizia del testo prima dell'invio
- **WHEN** un documento markdown contiene link con URL lunghi o supera `max_chars`
- **THEN** il sistema rimuove in memoria gli URL dai link markdown e tronca il testo a `max_chars` senza modificare il file `.md` su disco

### Requirement: Persistenza incrementale in classifications.jsonl
Il sistema SHALL salvare i risultati in `~/.c4a/classifications.jsonl` con al più una riga per `key`. Di default SHALL classificare solo le voci presenti in `ledger.jsonl` ma non ancora in `classifications.jsonl`, mentre con `reclassify=True` SHALL ricalcolare e sovrascrivere le voci selezionate.

#### Scenario: Esecuzione incrementale
- **WHEN** 10 documenti sono in `ledger.jsonl` e 7 sono già in `classifications.jsonl`
- **THEN** il sistema invia al modello solo i 3 documenti mancanti e conserva i 7 esistenti

#### Scenario: Riclassificazione forzata
- **WHEN** viene eseguita la classificazione con `reclassify=True`
- **THEN** il sistema riclassifica anche i documenti già presenti e aggiorna `classifications.jsonl` senza duplicare le chiavi

### Requirement: Raggruppamento per priorità e per tema
Il sistema SHALL formattare i risultati classificati producendo un raggruppamento ordinato per priorità (`high`, `medium`, `low`, `skip`) e un raggruppamento per `topic`.

#### Scenario: Vista raggruppata
- **WHEN** sono presenti documenti classificati con diversi `topic` e `priority`
- **THEN** il report mostra i documenti raggruppati prima per livello di priorità e poi per tema, includendo titolo, `reading_type` e `summary`
