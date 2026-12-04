# Proposal

## Why

L'utente vuole convertire le ultime email non lette della sua inbox Gmail in markdown, con un comando lanciato manualmente ogni ~2 giorni. Oggi c4a gestisce solo URL autenticati via Crawl4AI; Gmail come SPA non si presta a quel pattern (anti-bot, JS pesante, output non strutturato). Serve un modulo dedicato.

## What Changes

- Nuovo comando `c4a gmail fetch [--last N]` (default 10) che legge le ultime N email non lette in inbox e stampa markdown su stdout con oggetto, data, corpo.
- Nuovo modulo `src/c4a/gmail.py` che wrappa il binario `gog` (https://gogcli.sh/) via subprocess.
- Setup OAuth una tantum delegato a `gog auth` (nessuna gestione token dentro c4a).
- Nessuna nuova dipendenza Python; `gog` è un binario Go esterno installato dall'utente.

## Capabilities

### New Capabilities

- `gmail-fetch`: lettura delle ultime N email non lette da Gmail via `gog`, formattazione in markdown (oggetto/data/corpo), output su stdout.

### Modified Capabilities

(nessuna)

## Impact

- Codice: nuovo `src/c4a/gmail.py`; aggiunta di un sub-Typer `gmail` in `src/c4a/cli.py`.
- Dipendenze: nessuna Python. Dipendenza esterna runtime: binario `gog` (installazione manuale utente).
- Stato: token/credenziali OAuth gestiti da `gog` nella sua config dir; c4a non scrive nulla.
- Auth keyring: `GOG_KEYRING_PASSWORD` risolta dal wrapper da `pass show gog/keyring` (o env esistente), passata solo al subprocess.
- Documentazione: AGENTS.md aggiornato con il nuovo comando e il prerequisito `gog`.
