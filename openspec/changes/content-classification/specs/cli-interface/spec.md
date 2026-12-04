# Spec Delta

## ADDED Requirements

### Requirement: Classify command
Il sistema SHALL fornire un comando `c4a classify` con opzioni opzionali `--source` (ripetibile, per filtrare per sorgente), `--reclassify` (per ricalcolare anche i documenti già classificati) e `--model` (per sovrascrivere il modello configurato in `sources.toml`). SHALL stampare il report raggruppato per priorità e per tema su stdout, eventuali errori su stderr, e uscire con codice 0 al completamento (o codice 1 se mancano variabili d'ambiente / configurazione invalida).

#### Scenario: Classificazione dei nuovi documenti
- **WHEN** l'utente esegue `c4a classify` con `OPENROUTER_API_KEY` impostata
- **THEN** il sistema classifica i documenti non ancora presenti in `classifications.jsonl`, aggiorna il file, stampa il raggruppamento su stdout ed esce con codice 0

#### Scenario: Filtro per sorgente e riclassificazione
- **WHEN** l'utente esegue `c4a classify --source inbox --reclassify`
- **THEN** il sistema riclassifica tutti i documenti della sorgente `inbox`, aggiorna `classifications.jsonl` e stampa il report per `inbox`

#### Scenario: Chiave OpenRouter assente
- **WHEN** l'utente esegue `c4a classify` senza `OPENROUTER_API_KEY`
- **THEN** il sistema stampa `missing env vars: OPENROUTER_API_KEY` su stderr senza traceback ed esce con codice 1
