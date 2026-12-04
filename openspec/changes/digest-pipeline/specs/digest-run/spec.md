# Spec Delta

## Purpose

Definisce la semantica di una esecuzione batch di sincronizzazione delle sorgenti (`c4a sync`): ordine delle operazioni, aggiornamento dei watermark, limiti per esecuzione, isolamento degli errori e codici di uscita.

## ADDED Requirements

### Requirement: Esecuzione batch di tutte o singole sorgenti

Il sistema SHALL eseguire in batch tutte le sorgenti configurate in `sources.toml` (o solo quelle selezionate tramite opzione CLI), acquisire i nuovi documenti, salvarli su disco e aggiornare il watermark di ciascuna sorgente completata con successo.

#### Scenario: Esecuzione completa di tutte le sorgenti
- **WHEN** l'utente avvia `c4a sync` con configurazione valida
- **THEN** il sistema interroga ciascuna sorgente col rispettivo watermark, scarica i nuovi contenuti e aggiorna i watermark

#### Scenario: Filtro per sorgente specifica
- **WHEN** l'utente avvia `c4a sync --source <nome>`
- **THEN** il sistema esegue solo la sorgente indicata e aggiorna solo il suo watermark

### Requirement: Limiti di lavoro e concorrenza

Il sistema SHALL rispettare un numero massimo di nuovi elementi per sorgente (`max_items`) e un limite di concorrenza nei fetch web (`concurrency`), raggruppando i fetch per sito così da riutilizzare la stessa istanza di browser/sessione per host.

#### Scenario: Pagina indice o feed con molti elementi
- **WHEN** una sorgente produce più candidati nuovi di `max_items`
- **THEN** il sistema ne acquisisce al massimo `max_items` in quell'esecuzione

### Requirement: Isolamento dei fallimenti per sorgente e per documento

Se una sorgente fallisce durante la scoperta o se il fetch di un singolo articolo fallisce, il sistema SHALL stampare l'errore su stderr e proseguire con gli altri documenti e le altre sorgenti. Il watermark di una sorgente MUST NOT avanzare se la scoperta della sorgente fallisce.

#### Scenario: Sorgente irraggiungibile
- **WHEN** una sorgente restituisce un errore durante l'interrogazione
- **THEN** il sistema segnala l'errore su stderr, non aggiorna il watermark di quella sorgente e continua con le altre sorgenti

#### Scenario: Singolo articolo fallito
- **WHEN** l'acquisizione di un singolo URL restituisce un esito diverso da `ok`
- **THEN** il sistema non salva un file vuoto, non registra l'URL nel ledger (così resta riprocessabile) e prosegue con gli altri URL

### Requirement: Errore di configurazione blocca prima del lavoro

Se `sources.toml` è invalido o se viene richiesta una sorgente inesistente, il sistema SHALL fallire con un messaggio su stderr ed uscire con codice 1 prima di avviare browser o chiamate di rete.

#### Scenario: Configurazione invalida
- **WHEN** `sources.toml` contiene un errore di sintassi o un campo obbligatorio mancante
- **THEN** il sistema stampa il problema su stderr ed esce con codice 1 senza avviare acquisizioni
