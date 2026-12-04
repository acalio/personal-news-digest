# Spec Delta

## ADDED Requirements

### Requirement: Ricerca incrementale con watermark e account opzionale

Il modulo Gmail SHALL permettere di cercare e scaricare email combinando una query arbitraria (default `is:unread in:inbox`) con un watermark temporale (`after:<epoch>`), un account opzionale (`--account`) e una lista di thread ID già noti da saltare, restituendo i messaggi nuovi con `id`, `subject`, `from`, `date` e `markdown`.

#### Scenario: Ricerca con watermark
- **WHEN** viene invocata la raccolta Gmail con un timestamp `after`
- **THEN** il sistema passa `after:<epoch>` nella query a `gog gmail search` e scarica solo i thread non presenti tra gli ID già visti

#### Scenario: Account configurato
- **WHEN** la sorgente Gmail specifica un `account`
- **THEN** il sistema passa `--account <account>` ai comandi `gog`

#### Scenario: Compatibilità con c4a gmail fetch
- **WHEN** l'utente esegue `c4a gmail fetch --last N`
- **THEN** il comportamento esistente (stampa su stdout delle ultime N email non lette separate da `---`) rimane invariato
