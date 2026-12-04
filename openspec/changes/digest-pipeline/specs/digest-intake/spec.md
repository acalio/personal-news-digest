# Spec Delta

## Purpose

Definisce il censimento estendibile delle sorgenti (`sources.toml`), la scoperta incrementale tramite watermark per siti web (pagina indice -> articoli), Gmail (email non lette dal watermark -> corpo markdown) e feed RSS/Atom, e il salvataggio locale con deduplica idempotente.

## ADDED Requirements

### Requirement: Censimento sorgenti e registro estendibile

Il sistema SHALL caricare le sorgenti da monitorare da `sources.toml` (default di pacchetto sovrascrivibile in `~/.c4a/sources.toml`), in cui ogni sorgente dichiara un `type` e i parametri specifici del tipo. Il modulo delle sorgenti SHALL risolvere ciascun `type` tramite un registro estendibile e SHALL fallire con `ConfigError` se un tipo è sconosciuto o se mancano i campi obbligatori per quel tipo.

#### Scenario: Sorgente valida configurata
- **WHEN** `sources.toml` definisce una sorgente con `type` registrato (`web`, `gmail` o `rss`) e i relativi campi obbligatori
- **THEN** il sistema la carica e la rende disponibile all'esecuzione batch

#### Scenario: Override utente in ~/.c4a/sources.toml
- **WHEN** `~/.c4a/sources.toml` definisce una nuova sorgente o ridefinisce una sorgente esistente
- **THEN** il sistema usa la definizione utente per quella sorgente senza richiedere modifiche al codice

#### Scenario: Tipo di sorgente sconosciuto o campo mancante
- **WHEN** una sorgente in `sources.toml` ha un `type` non registrato o omette un campo richiesto (es. `url` per `web`/`rss`)
- **THEN** il sistema solleva `ConfigError` indicando il nome della sorgente e il problema

#### Scenario: Registrazione di una nuova tipologia di sorgente
- **WHEN** uno sviluppatore registra un nuovo handler nel registro delle sorgenti per un nuovo `type`
- **THEN** il sistema accetta sorgenti di quel `type` in `sources.toml` e le esegue nel batch senza modificare il loop di orchestrazione

### Requirement: Sorgente Web tramite pagina indice

Per una sorgente di tipo `web`, il sistema SHALL scaricare la pagina indice configurata (`url`), estrarre i link HTTP(S) presenti nella pagina (applicando il filtro opzionale `link_pattern`), scartare gli URL già presenti nel ledger e scaricare in markdown i singoli articoli nuovi.

#### Scenario: Pagina indice con articoli nuovi e già visti
- **WHEN** la pagina indice di una sorgente `web` contiene link ad articoli di cui alcuni sono già nel ledger e altri sono nuovi
- **THEN** il sistema scarica e salva solo gli articoli nuovi

#### Scenario: Filtro link_pattern
- **WHEN** una sorgente `web` configura `link_pattern`
- **THEN** il sistema considera come candidati solo i link della pagina indice che soddisfano l'espressione regolare

### Requirement: Sorgente Gmail incrementale con watermark

Per una sorgente di tipo `gmail`, il sistema SHALL interrogare Gmail usando la query configurata (default `is:unread in:inbox`) ristretta alle email successive al watermark dell'ultima esecuzione per quella sorgente, e SHALL salvare il corpo di ciascuna email nuova come documento markdown.

#### Scenario: Prima esecuzione senza watermark
- **WHEN** una sorgente `gmail` viene eseguita per la prima volta e non ha ancora un watermark
- **THEN** il sistema esegue la query configurata fino al limite massimo di elementi, salva le email in markdown e registra il nuovo watermark

#### Scenario: Esecuzione successiva con watermark
- **WHEN** una sorgente `gmail` ha un watermark registrato dall'ultima esecuzione
- **THEN** il sistema interroga Gmail filtrando per data successiva al watermark (`after:<watermark>`) e salva solo le email nuove non ancora nel ledger

### Requirement: Sorgente da feed RSS/Atom

Per una sorgente di tipo `rss`, il sistema SHALL leggere il feed RSS 2.0 o Atom all'URL configurato, selezionare le entry nuove rispetto al watermark e al ledger, e scaricare gli articoli corrispondenti tramite Crawl4AI.

#### Scenario: Feed con entry nuove
- **WHEN** un feed contiene entry il cui URL canonico non è presente nel ledger (e successive al watermark se datate)
- **THEN** il sistema scarica il testo degli articoli linkati e li salva in locale

### Requirement: Persistenza del watermark e deduplica

Il sistema SHALL persistere per ogni sorgente il watermark dell'ultima esecuzione riuscita in `~/.c4a/state.json` e SHALL registrare ogni elemento acquisito in un ledger append-only `~/.c4a/ledger.jsonl` con chiavi tipizzate (`gmail:<thread-id>`, `url:<canonica>`), normalizzando le URL dai parametri di tracciamento (`utm_*`, `fbclid`, `gclid`) e dal frammento.

#### Scenario: Rerun immediato
- **WHEN** l'utente esegue due volte consecutive lo scaricamento batch senza che siano usciti nuovi contenuti
- **THEN** la seconda esecuzione non riscarica alcun articolo o email già acquisiti

#### Scenario: URL con parametri di tracking
- **WHEN** un link contiene parametri `utm_*`, `fbclid`, `gclid` o un `#fragment`
- **THEN** il sistema li rimuove prima di verificare e registrare la chiave nel ledger

### Requirement: Storage locale dei documenti

Il sistema SHALL salvare ogni documento acquisito come file markdown in `~/.c4a/library/<sorgente>/<YYYY-MM-DD>-<slug>.md` e registrare percorso e metadati nel ledger. MUST NOT usare un database.

#### Scenario: Documento salvato su disco
- **WHEN** un articolo o una email viene acquisito con successo da una sorgente
- **THEN** il file `.md` viene scritto sotto `~/.c4a/library/<sorgente>/` e la relativa voce viene aggiunta a `ledger.jsonl`
