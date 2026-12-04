# gmail-fetch Specification

## Purpose

Consente all'utente di leggere le ultime N email non lette della propria inbox Gmail come markdown su stdout, per uso manuale periodico o piping verso altri strumenti.

## Requirements

### Requirement: Recupero ultime email non lette

Il sistema SHALL recuperare le ultime N email non lette presenti nella inbox Gmail dell'account autenticato, con N configurabile via flag `--last` e default 10.

#### Scenario: Recupero con default

- **WHEN** l'utente esegue `c4a gmail fetch` senza flag
- **THEN** il sistema recupera fino a 10 email non lette in inbox e stampa il markdown su stdout

#### Scenario: Recupero con N custom

- **WHEN** l'utente esegue `c4a gmail fetch --last 5`
- **THEN** il sistema recupera fino a 5 email non lette in inbox

#### Scenario: Inbox senza non lette

- **WHEN** non ci sono email non lette in inbox
- **THEN** il sistema stampa output vuoto su stdout ed esce con codice 0

### Requirement: Formato markdown per ogni email

Per ogni email il sistema SHALL stampare oggetto come heading H1, mittente e data come metadati in grassetto, corpo come testo plain, e un separatore `---` tra email consecutive.

#### Scenario: Rendering email singola

- **WHEN** il sistema ha recuperato un'email con Subject, From, Date e corpo
- **THEN** stdout contiene `# <Subject>`, riga `**From:** <From>`, riga `**Date:** <Date>`, corpo, e riga `---`

#### Scenario: Nessun allegato incluso

- **WHEN** un'email contiene allegati
- **THEN** il corpo markdown non include allegati né riferimenti ad essi

### Requirement: Operazione read-only

Il sistema MUST NOT modificare lo stato delle email su Gmail: le email recuperate restano non lette.

#### Scenario: Stato unread preservato

- **WHEN** un'email non letta viene recuperata con successo
- **THEN** l'email risulta ancora non letta su Gmail al termine del comando

### Requirement: Prerequisito binario gog

Il sistema SHALL richiedere il binario `gog` installato e autenticato. Se assente o non autenticato, il comando fallisce con messaggio su stderr ed exit code 1.

#### Scenario: gog non installato

- **WHEN** `gog` non è presente nel PATH
- **THEN** il comando stampa su stderr un messaggio che indica come installarlo ed esce con codice 1

#### Scenario: gog non autenticato

- **WHEN** `gog` è installato ma l'utente non ha completato l'OAuth
- **THEN** il comando propaga l'errore su stderr suggerendo `gog auth` ed esce con codice 1

### Requirement: Password del keyring gog

Il sistema SHALL fornire a `gog` la password del keyring via `GOG_KEYRING_PASSWORD`, usando la variabile già presente nell'ambiente se settata, altrimenti leggendola da `pass show gog/keyring`. La password MUST NOT essere stampata né scritta su disco.

#### Scenario: Variabile già nell'ambiente

- **WHEN** `GOG_KEYRING_PASSWORD` è già settata nella shell
- **THEN** il sistema la usa così com'è e non invoca `pass`

#### Scenario: Variabile assente, pass disponibile

- **WHEN** `GOG_KEYRING_PASSWORD` non è settata e `pass show gog/keyring` restituisce la password
- **THEN** il sistema passa la prima riga a `gog` solo tramite l'ambiente del subprocess, senza stamparla

#### Scenario: pass o entry mancante

- **WHEN** `pass` non è installato o l'entry `gog/keyring` non esiste
- **THEN** il comando stampa su stderr un messaggio che indica il passo mancante (senza password) ed esce con codice 1
