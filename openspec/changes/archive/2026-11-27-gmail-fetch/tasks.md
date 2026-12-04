# Tasks

## 1. Setup manuale utente (prerequisito esterno)

- [x] 1.1 Installare `gog` seguendo https://gogcli.sh/install e verificare che `gog --version` risponda
- [x] 1.2 Verificare che `pass show gog/keyring` restituisca la password del keyring (prima riga) e che gpg sia sbloccato; in caso contrario creare/sbloccare l'entry
- [x] 1.3 Eseguire `gog auth` e completare OAuth con l'account Gmail; verificare che `GOG_KEYRING_PASSWORD="$(pass show gog/keyring)" gog gmail search 'is:unread in:inbox' --max 1 --json` ritorni JSON valido

## 2. Modulo gmail

- [x] 2.1 Creare `src/c4a/gmail.py` con funzione `fetch_unread(n: int) -> str` che chiama `gog gmail search 'is:unread in:inbox' --max N --json` via subprocess; verificare che ritorni lista di id parse-able
- [x] 2.2 Aggiungere in `gmail.py` per ogni id la chiamata `gog gmail get <id> --sanitize-content --json` e parsing di Subject/From/Date/body; verificare su almeno 2 email reali che i campi siano popolati
- [x] 2.3 Aggiungere in `gmail.py` formatter markdown: `# Subject`, `**From:**`, `**Date:**`, corpo, separatore `---`; verificare che il formato rispetti la spec (heading H1, grassetto, separatore)
- [x] 2.4 Gestire errori: `shutil.which("gog")` assente → RuntimeError con link install; subprocess returncode != 0 → RuntimeError con stderr di gog; verificare che entrambi i casi sollevino eccezione con messaggio chiaro
- [x] 2.5 Aggiungere helper `_gog_env()` in `gmail.py`: se `GOG_KEYRING_PASSWORD` è già settata usarla, altrimenti `pass show gog/keyring` e prendere la prima riga; passarla solo nell'env del subprocess `gog` senza mai loggarla; verificare che con `pass` assente o entry mancante sollevi RuntimeError con messaggio chiaro
- [x] 2.6 Aggiungere test `tests/test_gmail.py` con mock di `subprocess.run` che copra: parsing JSON valido, inbox vuota (output vuoto, exit 0), gog assente, gog errore, keyring da env già settata, keyring da `pass`, `pass` assente → errore; verificare `uv run pytest tests/test_gmail.py -q` verde

## 3. CLI

- [x] 3.1 Aggiungere in `src/c4a/cli.py` sub-Typer `gmail` con comando `fetch` e flag `--last` (default 10); markdown su stdout, errori su stderr via `_die`, exit 0/1; verificare `uv run c4a gmail fetch --help` stampa help corretto
- [x] 3.2 Smoke test end-to-end manuale: `uv run c4a gmail fetch --last 3` stampa markdown delle email reali e le email restano non lette su Gmail web

## 4. Documentazione

- [x] 4.1 Aggiornare AGENTS.md: nuovo comando `c4a gmail fetch`, prerequisito binario `gog` + `gog auth`, nota che Gmail non usa `sites.toml`; verificare che le istruzioni siano riproducibili leggendo solo AGENTS.md

## Workflow follow-up

- Archiviare la change dopo che tutti i task sono completi e i test verdi.
- Verificare il risultato archiviato con `openspec list --specs`.
