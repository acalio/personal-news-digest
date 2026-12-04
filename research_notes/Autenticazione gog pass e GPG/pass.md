# pass (standard Unix password manager) — scopo, architettura, setup iniziale e uso con gog/keyring

Ricerca basata su fonti primarie: sito ufficiale e man page di `pass` (passwordstore.org / git.zx2c4.com), GNU Privacy Handbook (gnupg.org), Bash Reference Manual (gnu.org). Contesto: setup su WSL/Linux, voce da creare: `gog/keyring`.

## Q1: Cosa fa esattamente `pass init` e cosa succede durante `insert`/`show`?

### Takeaway
`pass init <gpg-id>` crea `~/.password-store` e vi scrive l'ID della chiave GPG da usare (file `.gpg-id`); da quel momento `insert` cifra il testo immesso con la **chiave pubblica** corrispondente in un file `.gpg`, mentre `show` lo **decifra con la chiave privata**, sbloccata dalla passphrase via gpg-agent.

### Cited Findings
- "The init command must be run before other commands in order to initialize the password store with the correct gpg key id. Passwords are encrypted using the gpg key set with init." — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Sintassi init: `init [--path=sub-folder, -p sub-folder] gpg-id...` — si possono indicare più gpg-id (ogni password cifrata per più destinatari); con `-p` si assegnano chiavi diverse a sotto-cartelle; se l'unico gpg-id è una stringa vuota, il `.gpg-id` di quella cartella viene rimosso. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Se il gpg-id indicato a init differisce da quello dei file esistenti, "these files will be reencrypted to use the new id"; si raccomanda gpg-agent per non reinserire la passphrase a ogni decifratura batch. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Esempio di init: `pass init "ZX2C4 Password Storage Key"` produce `mkdir: created directory '/home/zx2c4/.password-store'` e `Password store initialized for ...`; si può usare la propria chiave GPG standard oppure una dedicata al password store. — [passwordstore.org](https://www.passwordstore.org/)
- `insert [--echo|-e | --multiline|-m] [--force|-f] pass-name`: legge la nuova password da standard input; **senza `-e` disabilita l'echo da tastiera e chiede la password due volte**; chiede conferma prima di sovrascrivere (salvo `-f`); alias `add`. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- `show [--clip|-c] [--qrcode|-q] pass-name`: "Decrypt and print a password named pass-name"; con `-c` copia la prima riga nella clipboard tramite xclip/wl-clipboard e la ripristina dopo 45 s (`PASSWORD_STORE_CLIP_TIME`). — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Senza comando esplicito, il default è `show` o `ls` a seconda dell'argomento. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- `ls subfolder` (alias `list`, e `find`/`search`) mostra l'albero dei nomi delle password con `tree(1)`. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- "There will be a nice password input dialog using the standard gpg-agent (which can be configured to stay authenticated for several minutes), since all passwords are encrypted." — [passwordstore.org](https://www.passwordstore.org/)
- Modello GPG sottostante: si cifra con la chiave pubblica del destinatario (`--encrypt --recipient`); il documento cifrato "can only be decrypted by someone with a private key that complements one of the recipients' public keys"; in decifratura gpg chiede "a passphrase to unlock the secret key". — [GNU Privacy Handbook, cap. 1](https://www.gnupg.org/gph/en/manual/x108.html)
- Prerequisito operativo: "To be able to use pass, set up GnuPG. The trust level of the key used for pass must be 'ultimate'." — [ArchWiki: pass](https://wiki.archlinux.org/title/Pass)
- Installazione su Debian/Ubuntu (vale per WSL Ubuntu): `sudo apt-get install pass`. — [passwordstore.org](https://www.passwordstore.org/)

### Inferences
- `insert` equivale concettualmente a `gpg --encrypt --recipient <chiavi in .gpg-id>` sul testo immesso; `show` a `gpg --decrypt file.gpg`. `pass` stesso è descritto come "a very short and simple shell script" — [passwordstore.org](https://www.passwordstore.org/).
- La passphrase richiesta da gpg-agent durante `show` **non è la password della voce**: è la passphrase che protegge la chiave privata GPG. La password della voce è il contenuto decifrato.
- `pass init` non crea chiavi GPG: la chiave (pubblica+privata) deve già esistere nel keyring GnuPG dell'utente (`gpg --list-secret-keys` per verificarla; il requisito "ultimate" è normalmente soddisfatto dalle chiavi generate localmente).
- La chiave pubblica serve per scrivere (insert/edit/generate), la privata per leggere (show/grep): su una macchina con sola chiave pubblica si può aggiungere voci ma non leggerle.

### Gaps
- Nessuna.

## Q2: Quali file contengono configurazione, metadati e segreti cifrati?

### Takeaway
I segreti cifrati sono i file `~/.password-store/<percorso>/<nome>.gpg`; la configurazione è `~/.password-store/.gpg-id` (elenco dei gpg-id destinatari, uno per riga); i nomi di file e directory (cioè i titoli delle voci) sono **metadati in chiaro**; le chiavi GPG vere e proprie stanno in `~/.gnupg`, fuori dal controllo di pass.

### Cited Findings
- Sezione FILES del man page: `~/.password-store` è la directory di default; `~/.password-store/.gpg-id` "contains the default gpg key identification used for encryption and decryption. Multiple gpg keys may be specified in this file, one per line. If this file exists in any sub directories, passwords inside those sub directories are encrypted using those keys. This should be set using the init command."; `~/.password-store/.extensions` contiene le estensioni. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- L'operazione `rm` mostra il file reale sottostante, es. `/home/zx2c4/.password-store/Business/cheese-whiz-factory.gpg`. — [passwordstore.org](https://www.passwordstore.org/)
- "With pass, each password lives inside of a gpg encrypted file whose filename is the title of the website or resource"; i file cifrati "may be organized into meaningful folder hierarchies, copied from computer to computer, and, in general, manipulated using standard command line file management utilities". — [passwordstore.org](https://www.passwordstore.org/)
- Struttura delle voci: nessuno schema imposto; lo schema preferito dall'autore è multilinea (`pass insert -m`) con la password sulla prima riga e metadati (URL, username, risposte a domande segrete, PIN) sulle righe successive; `-c/--clip` copia solo la prima riga. Alternative: un file per dato in una sottocartella, o file `.meta` separati. — [passwordstore.org](https://www.passwordstore.org/)
- Variabili d'ambiente rilevanti: `PASSWORD_STORE_DIR` (cambia la directory dello store), `PASSWORD_STORE_KEY` (sovrascrive il gpg-id di init; consigliato l'hex fingerprint senza spazi), `PASSWORD_STORE_UMASK` (default `077`), `PASSWORD_STORE_GPG_OPTS`. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Il git init dello store committa anche `.gpg-id` (`create mode 100644 .gpg-id`): è un file di configurazione non segreto. — [man page ufficiale, EXTENDED GIT EXAMPLE](https://git.zx2c4.com/password-store/about/)
- GnuPG gestisce "your keyring containing your private keys and the certificates of others". — [GnuPG FAQ](https://www.gnupg.org/faq/gnupg-faq.html)

### Inferences
- L'albero delle directory (nomi di siti/servizi, es. `gog/keyring`) è leggibile senza chiave: è metadato, non segreto. Non mettere informazioni sensibili nei nomi delle voci.
- `.gpg-id` identifica chiavi **pubbliche**: perderlo non compromette nulla, e viene ricreato da `pass init`.
- Il perimetro del backup ha due metà indipendenti: `~/.password-store` (dati cifrati) e la chiave privata GPG in `~/.gnupg` (capacità di decifrare). Una senza l'altra è inutile.

### Gaps
- Il formato binario interno dei `.gpg` (pacchetti OpenPGP) non è dettagliato nelle fonti consultate: non necessario all'obiettivo.

## Q3: Quale password inserire per `gog/keyring` e perché non generarne una nuova?

### Takeaway
Va inserita la **password esistente** del keyring di gog, con `pass insert gog/keyring` (prompt interattivo a echo disabilitato: il segreto non transita mai sulla riga di comando né finisce nella history). `pass generate` creerebbe un valore nuovo **solo dentro il file .gpg**, senza cambiare la password reale del keyring: la voce risulterebbe sbagliata.

### Cited Findings
- `pass insert pass-name` legge da stdin con echo disabilitato e doppia conferma; quindi la password viene digitata al prompt, non come argomento del comando. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- `pass generate` "Generate a new password using /dev/urandom ... and insert into pass-name": agisce esclusivamente sul contenuto dello store. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- pass è uno strumento che "stores, retrieves, generates, and synchronizes passwords": non interagisce con servizi esterni per cambiare le credenziali lato servizio. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Nomi gerarchici tipo `Business/cheese-whiz-factory` sono la norma: `gog/keyring` è coerente con lo schema documentato (cartella `gog`, voce `keyring`). — [passwordstore.org](https://www.passwordstore.org/)
- Command substitution: "Bash performs command substitution by executing command in a subshell environment and replacing the command substitution with the standard output of the command"; dentro doppi apici non avvengono word splitting e filename expansion sul risultato. — [Bash Reference Manual, 3.5.4](https://www.gnu.org/software/bash/manual/html_node/Command-Substitution.html)

### Inferences e raccomandazioni (non da fonte primaria)
- **Sequenza sicura proposta** (coerente con i fatti citati):
  1. `gpg --list-secret-keys` → individuare l'ID/fingerprint della chiave esistente (o crearla con `gpg --full-generate-key` se assente — passo GnuPG, fuori da pass).
  2. `pass init <GPG_ID>` (una tantum; ricrea/aggiorna `.gpg-id`).
  3. `pass insert gog/keyring` → digitare al prompt la password **attuale** del keyring di gog (due volte, a echo spento). In history resta solo `pass insert gog/keyring`, nessun segreto.
  4. Uso: `gog ... --password "$(pass gog/keyring)"` (sintassi indicativa). In history resta il testo letterale `$(pass gog/keyring)`; il segreto esiste solo come stdout del subshell a runtime (fatto: command substitution espande a esecuzione — fonte Bash sopra).
- **Perché non `pass generate`**: generate scrive una password nuova in `gog/keyring.gpg`, ma il keyring di gog continuerebbe ad aspettarsi quella vecchia → disallineamento. Generate è corretto solo se prima si cambia davvero la password sul keyring e poi si registra il nuovo valore in pass.
- **Caveat argv**: con `"$(pass ...)"` il segreto compare negli argomenti del processo figlio (visibile in `ps` durante l'esecuzione). Se il tool supporta lettura da stdin, preferire `pass gog/keyring | tool --password-stdin`. Raccomandazione prudenziale, non da fonte citata.
- Se una voce esiste già, `insert` chiede conferma prima di sovrascrivere (a meno di `-f`): protezione anti-errore — [man page](https://git.zx2c4.com/password-store/about/).

### Gaps
- Le fonti su pass non trattano gog nello specifico (strumento esterno): la scelta del nome voce `gog/keyring` e il formato esatto di consumo da parte di gog vanno verificati nella documentazione di gog, non coperta da questa ricerca.

## Q4: Cosa si perde se si perdono la chiave privata GPG o la sua passphrase?

### Takeaway
Perdere la chiave privata (o dimenticarne la passphrase, che la rende inutilizzabile) equivale alla perdita definitiva di **tutte** le voci: i `.gpg` restano matematicamente decifrabili solo da chi possiede quella chiave privata sbloccata. Non esiste recupero lato pass.

### Cited Findings
- "If you lose your private key, then you will no longer be able to decrypt documents encrypted to you in the future or in the past, and you will not be able to make signatures. Losing sole possession of your private key is catastrophic." — [GNU Privacy Handbook, Daily use / Protecting your private key](https://gnupg.org/gph/en/manual/c481.html) (stesso testo in [GPH cap. 1](https://www.gnupg.org/gph/en/manual.html))
- Un documento cifrato "can only be decrypted by someone with a private key that complements one of the recipients' public keys"; per decifrare serve sbloccare la secret key con la passphrase ("You need a passphrase to unlock the secret key"). — [GPH, Encrypting and decrypting documents](https://www.gnupg.org/gph/en/manual/x108.html)
- La chiave privata è "further secured by a passphrase by the owner". — [IBM Developer: Using Open PGP...](https://developer.ibm.com/articles/au-gnupg) (fonte secondaria, coerente con GPH)

### Inferences
- Passphrase dimenticata ≡ chiave privata presente ma inutilizzabile: stesso esito pratico (i backup della chiave devono quindi includere un mezzo per ricordare/recuperare la passphrase, o la chiave esportata altrove).
- Con più gpg-id in `.gpg-id` (chiavi multiple), basta **una** delle chiavi private corrispondenti per decifrare (conseguenza del modello multi-destinatario GPG citato): è un modo documentato di ridurre il single point of failure — [man page init](https://git.zx2c4.com/password-store/about/) + [GPH x108](https://www.gnupg.org/gph/en/manual/x108.html).
- Chi ruba la chiave privata **e** ne conosce la passphrase decifra tutto lo store: la coppia chiave+passphrase è il vero segreto maestro.

### Gaps
- Nessuna fonte ufficiale di pass tratta un flusso di disaster recovery dedicato: il recupero si riduce a "ripristinare chiave privata + copia di ~/.password-store" (inferenza dai fatti sopra).

## Q5: Quali accortezze di backup e sicurezza sono supportate dalle fonti?

### Takeaway
Le fonti supportano tre pilastri: (1) backup della **chiave privata GPG + certificato di revoca** su supporto write-protected in luogo sicuro (GnuPG); (2) store come **repo git** con remote per history e sincronizzazione (pass); (3) rotazione chiavi rieseguendo `pass init` con un nuovo gpg-id, che **ricifra automaticamente** i file esistenti.

### Cited Findings
- "Regardless of how you use GnuPG you should store the public key's revocation certificate and a backup of your private key on write-protected media in a safe place. For example, you could burn them on a CD-ROM and store them in your safe deposit box at the bank in a sealed envelope." — [GNU Privacy Handbook, c481](https://gnupg.org/gph/en/manual/c481.html)
- `pass git init` inizializza lo store come repo e committa i contenuti esistenti (incluso `.gpg-id`); da quel momento "all password store modification commands will cause a corresponding git commit"; sincronizzazione con `pass git push` / `pass git pull` verso un remote (esempio ufficiale: `pass git remote add origin kexec.com:pass-store`, poi `pass git push -u --all`). — [passwordstore.org](https://www.passwordstore.org/) e [man page, EXTENDED GIT EXAMPLE](https://git.zx2c4.com/password-store/about/)
- Commit firmati opzionali: `pass git config --bool --add pass.signcommits true`. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Reinit/cambio chiave: rieseguendo `init` con un gpg-id diverso, "these files will be reencrypted to use the new id" (con gpg-agent per evitare prompt ripetuti durante la decifratura batch). Con `-p` si possono assegnare chiavi diverse a sotto-cartelle; `mv`/`cp` ricifrano selettivamente verso le chiavi della destinazione. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Misure di igiene integrate: `edit` usa file temporanei in `/dev/shm` per non scrivere su settori di disco difficili da cancellare; umask di default `077` sui file modificati da pass; clipboard auto-ripristinata dopo 45 s con `-c`. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)
- Estensioni: abilitabili con `PASSWORD_STORE_ENABLE_EXTENSIONS=true`, in `~/.password-store/.extensions/COMMAND.bash`; quelle di sistema sono sempre attive. — [passwordstore.org](https://www.passwordstore.org/)
- Opzione hardening avanzata: `PASSWORD_STORE_SIGNING_KEY` obbliga firma detached dei file `.gpg-id`. — [man page ufficiale](https://git.zx2c4.com/password-store/about/)

### Inferences e raccomandazioni (non da fonte primaria)
- Backup minimo coerente con le fonti: (a) `~/.password-store` intero (git remote privato **oppure** copia della directory) + (b) export della chiave privata (`gpg --export-secret-keys`, conservato come raccomanda GPH) + (c) mezzo per la passphrase. Il git remote da solo NON basta: contiene solo dati cifrati, non la chiave.
- Reinit/rotazione: utile solo in caso di compromissione o cambio chiave; è l'unica procedura di "reinit" documentata (non esiste un comando separato) — da fare a store integro e chiave vecchia ancora disponibile per la ricifratura.
- Nota WSL: `-c/--clip` dipende da xclip o wl-clipboard (fonte: man page); su WSL la clipboard X/Wayland non è sempre configurata → per il flusso gog preferire `$(pass gog/keyring)` su stdout, che non richiede clipboard. Raccomandazione operativa, le fonti non trattano WSL.
- Su filesystem Windows montati (`/mnt/c`) i permessi Unix non sono affidabili: tenere `~/.password-store` e `~/.gnupg` nel filesystem Linux di WSL, non sotto `/mnt/c`. Raccomandazione prudenziale, non da fonte citata in questa ricerca.

### Gaps
- Nessuna fonte ufficiale su backup automatico/schedulato specifico per pass (la prassi community è git remote o backup generico di file).
- Nessuna documentazione ufficiale su comportamento specifico in WSL (gpg-agent, pinentry, clipboard): da verificare empiricamente sull'ambiente reale.
