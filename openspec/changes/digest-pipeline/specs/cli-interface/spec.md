# Spec Delta

## ADDED Requirements

### Requirement: Sync batch command

Il sistema SHALL fornire un comando `c4a sync` per scaricare in batch i nuovi contenuti dalle sorgenti censite, con opzioni opzionali `--source` (ripetibile, per eseguire solo specifiche sorgenti) e `--url` (ripetibile, per scaricare e salvare anche URL manuali). SHALL stampare il riepilogo su stdout, eventuali errori/avvisi su stderr, e uscire con codice 0 quando la run termina (anche con 0 nuovi documenti).

#### Scenario: Sync di tutte le sorgenti
- **WHEN** l'utente esegue `c4a sync`
- **THEN** il sistema processa tutte le sorgenti configurate, salva i nuovi documenti in `~/.c4a/library/` ed esce con codice 0

#### Scenario: Sync senza novità
- **WHEN** l'utente esegue `c4a sync` e non ci sono nuovi elementi rispetto ai watermark/ledger
- **THEN** il sistema termina senza errori ed esce con codice 0

#### Scenario: Errore di configurazione o sorgente sconosciuta
- **WHEN** l'utente esegue `c4a sync --source inesistente` o `sources.toml` è invalido
- **THEN** il sistema stampa l'errore su stderr senza traceback ed esce con codice 1

#### Scenario: Help del comando
- **WHEN** l'utente esegue `c4a sync --help`
- **THEN** il sistema mostra le opzioni disponibili ed esce con codice 0
