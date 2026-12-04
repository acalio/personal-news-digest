# Design

## Context

`c4a sync` acquisisce i documenti dalle sorgenti configurate in `sources.toml`, salva i file markdown in `~/.c4a/library/<sorgente>/` e registra i metadati in `~/.c4a/ledger.jsonl` (`key`, `source`, `path`, `ts`, `title`, `sender?`, `date?`, `url?`).
`agent.py` usa già `AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=OPENROUTER_API_KEY)`.
Vedi `proposal.md` per la motivazione.

## Goals / Non-Goals

**Goals:**
- Classificare in batch i documenti presenti in `ledger.jsonl` tramite un modello fast/System-1 su OpenRouter (`typesafe/jev-1.14` di default, configurabile in `sources.toml` sotto `[classify]`).
- Assegnare a ogni documento una tassonomia chiusa (`topic`, `reading_type`, `priority`) più `tags` secondari e `summary` in una frase.
- Salvare i risultati in `~/.c4a/classifications.jsonl` (1 riga per `key`, separato da `ledger.jsonl` e senza modificare i file `.md`).
- Esporre il comando `c4a classify` che classifica solo i nuovi documenti (o ricalcola con `--reclassify`) e stampa la vista raggruppata per priorità e per tema.

**Non-Goals:**
- Nessuna esecuzione automatica dentro `c4a sync`: `c4a classify` è un comando esplicito separato.
- Nessuna modifica ai file `.md` in `~/.c4a/library/` o a `~/.c4a/ledger.jsonl`.
- Nessuno split delle newsletter multi-link in sotto-documenti (vengono classificate con `reading_type = "roundup"`).

## Decisions

### D1 - Configurazione in `sources.toml` (`[classify]`)

In `src/c4a/sources.toml` (e override in `~/.c4a/sources.toml`) viene aggiunta la sezione riservata `[classify]`:

```toml
[classify]
model = "typesafe/jev-1.14"
concurrency = 8
max_chars = 3500
```

`sources._parse` ignora la chiave riservata `"classify"` durante il caricamento delle sorgenti di sync, evitando collisioni con il registro `SOURCES`. `load_classify_config()` fonde `[classify]` del file shipped con l'eventuale override in `~/.c4a/sources.toml`. La chiave API viene letta da `OPENROUTER_API_KEY` (come in `agent.py`).

### D2 - Tassonomia chiusa e contratto Decisions API (`/api/alpha/decisions`)

`typesafe/jev-1.14` è un modello System-1 servito dall'endpoint OpenRouter `POST https://openrouter.ai/api/alpha/decisions` (non `chat/completions`), che accetta `state` e una mappa `questions` di tipo `choice` restituendo `answers.<key>.choice` deterministico con probabilità calibrate:

- **`topic`**:
  - `gen_ai` (LLM, agenti, MCP, evals, modelli generativi)
  - `data_science_eng` (data engineering, pipeline, analytics, ML classico/statistica)
  - `software_eng` (linguaggi es. Python/Rust, kernel, infrastruttura, architettura, engineering management)
  - `tech_business` (mercato tech, semiconduttori, aziende, policy/economia dell'AI)
  - `geopolitics_econ` (macroeconomia, fisco, elezioni, geopolitica, conflitti)
  - `science_hardware` (scienza, fisica, spazio, biomedicina, matematica, robotica/elettronica)
  - `culture_misc` (cultura, musica, giochi, società, letture generali)
  - `noise` (email promozionali/sconti, gift guide, pagine indice di sezione, pagine di servizio/login)
- **`reading_type`**:
  - `deep_dive` (articolo lungo, tecnico o d'analisi approfondita)
  - `brief` (notizia singola o articolo breve)
  - `roundup` (newsletter o rassegna multi-notizia con molti link)
  - `essay` (opinione, editoriale, riflessione)
  - `repo_tool` (repository codice, libreria, release, documentazione tecnica)
  - `skip` (non è un contenuto da leggere: promo, indice, pagina vuota/servizio)
- **`priority`**:
  - `high` (temi core `gen_ai`, `data_science_eng`, `software_eng` con alto valore informativo)
  - `medium` (approfondimenti interessanti in `tech_business`, `science_hardware`, `essay`, `geopolitics_econ`)
  - `low` (curiosità, `culture_misc`, cronaca locale)
  - `skip` (`noise` / `reading_type == "skip"`)
- **`tags`**: lista di 0-5 stringhe corte lowercase (es. `["python", "mcp", "rust"]`).
- **`summary`**: 1 frase sintetica che descrive il contenuto.

Se il modello restituisce un valore fuori enum (o JSON malformato dopo l'estrazione del blocco JSON), il parser applica un fallback sicuro (`topic="culture_misc"`, `reading_type="brief"`, `priority="low"`) o registra l'errore su stderr senza interrompere il batch.

### D3 - Pre-processing del testo in memoria

Le email (Substack/Beehiiv) contengono URL di tracking lunghi centinaia di caratteri che gonfiano i token senza valore semantico. Prima della chiamata LLM:
1. I link markdown `[testo](url)` vengono ridotti a `testo` e gli URL grezzi `https?://\S+` vengono rimossi o accorciati in memoria.
2. Il testo pulito viene troncato a `max_chars` (default 3500 caratteri) e inviato insieme ai metadati del ledger (`source`, `title`, `sender`).

### D4 - Storage in `~/.c4a/classifications.jsonl`

- Ogni riga è un oggetto JSON con `key`, `source`, `path`, `title`, `topic`, `reading_type`, `priority`, `tags`, `summary`, `model`, `ts`.
- `store.load_classifications(root)` restituisce `dict[str, dict]` indicizzato per `key`.
- `store.save_classifications(rows, root)` aggiorna il dizionario per `key` e scrive `~/.c4a/classifications.jsonl` mantenendo al più una riga per `key` (così `--reclassify` non crea duplicati).

### D5 - Output di `c4a classify`

Al termine della classificazione, `c4a classify` stampa su stdout le voci classificate (filtrate per `--source` se passato, escludendo `priority == "skip"` o mostrandole in fondo come conteggio) in due sezioni:
1. **Per Priorità** (`high` -> `medium` -> `low` -> `skip`)
2. **Per Topic** (`gen_ai`, `data_science_eng`, `software_eng`, ...)

## Risks / Trade-offs

- [Modelli System-1 che restituiscono JSON racchiuso in markdown fence ` ```json `] -> il parser estrae il primo oggetto `{...}` prima di `json.loads`.
- [File `.md` cancellato manualmente da `library/` ma ancora nel ledger] -> `classify` logga un avviso su stderr e salta la voce senza fallire l'intera run.
- [Fallimento temporaneo API OpenRouter su un singolo documento] -> errore isolato su stderr per quel documento; gli altri documenti completati vengono comunque salvati in `classifications.jsonl` zodat la run successiva riprenda solo i mancanti.
