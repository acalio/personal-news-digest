# GnuPG, gpg-agent, pinentry e passaggio di segreti via ambiente shell

Note di ricerca per report utente. Solo fonti pubbliche; nessun segreto reale letto o generato. Data: 27 novembre 2026.

## Quali strumenti sono GnuPG/gpg, gpg-agent e pinentry e quale problema risolve ciascuno?

### Takeaway
GnuPG (`gpg`) è l'implementazione OpenPGP per cifratura e firma; gestisce il modello a coppie di chiavi pubblica/privata con chiave primaria e sottochiavi. `gpg-agent` è un demone che custodisce le chiavi private (e le passphrase in cache) così `gpg` non le tocca mai direttamente; `pinentry` è il piccolo programma di dialogo che `gpg-agent` usa per chiedere la passphrase in modo sicuro. `~/.gnupg` è la home directory dove vivono chiavi, configurazione e certificati di revoca.

### Cited Findings
- `gpg` è "the OpenPGP part of the GNU Privacy Guard (GnuPG)", strumento per cifratura e firma digitale con gestione completa delle chiavi secondo lo standard OpenPGP. — [gpg(1) man page, Arch manual pages](https://man.archlinux.org/man/gpg.1)
- In un sistema a chiave pubblica ogni utente ha una coppia: chiave privata (segreta, mai rivelata) e chiave pubblica (distribuibile a chiunque). GnuPG usa uno schema più sofisticato: una **coppia primaria** (primary keypair) più zero o più **coppie subordinate** (subkey), gestite come un unico bundle. — [GNU Privacy Handbook](https://www.gnupg.org/gph/en/manual.html)
- La chiave primaria deve essere capace di firmare; la cifratura avviene tipicamente con una sottochiave dedicata. I ruoli sono diversi: la master key raccoglie le firme di certificazione degli altri e non la si vuole sostituire; la sottochiave di cifratura può essere cambiata periodicamente perché se compromessa espone tutti i documenti cifrati con quella chiave. È sensato avere una sola sottochiave di cifratura attiva alla volta. — [GNU Privacy Handbook](https://www.gnupg.org/gph/en/manual.html)
- Nella lista chiavi, `pub` identifica la master signing key pubblica e `sub` le sottochiavi; ogni chiave ha un ID, data di creazione, scadenza; gli user ID legano la chiave a una persona reale (nome, email). — [GNU Privacy Handbook](https://www.gnupg.org/gph/en/manual.html)
- `gpg-agent` è "a daemon to manage secret (private) keys independently from any protocol", backend di `gpg`, `gpgsm` e altre utility; viene avviato automaticamente su richiesta da `gpg`/`gpgconf`/`gpg-connect-agent`, non va avviato a mano. Per terminarlo: `gpgconf --kill gpg-agent`. — [Invoking GPG-AGENT, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Invoking-GPG_002dAGENT.html)
- `pinentry` è "a small collection of dialog programs that allow GnuPG to read passphrases and PIN numbers in a secure manner", con versioni GTK, Qt e testuale (Curses). — [pinentry, gnupg.org](https://www.gnupg.org/related_software/pinentry/index.html)
- Il manuale raccomanda di avere un pinentry installato nel percorso di default (o configurarlo con `pinentry-program`) e di impostare `GPG_TTY=$(tty)` + `export GPG_TTY` nel file di init della shell, perché l'agent deve sapere su quale tty/display far apparire il prompt. — [Invoking GPG-AGENT, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Invoking-GPG_002dAGENT.html)
- La home directory di GnuPG è di default `~/.gnupg`; contiene `gpg-agent.conf` (configurazione agent), `gpg.conf` (opzioni gpg) e può essere spostata con `--homedir` o la variabile ambiente `GNUPGHOME`. — [Agent Options, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Agent-Options.html); [gpg(1) man page](https://man.archlinux.org/man/gpg.1)
- GnuPG **non memorizza la chiave privata in chiaro su disco**: la cifra con un algoritmo simmetrico, ed è per questo che serve una passphrase per usarla. Un attaccante deve superare due barriere: (1) ottenere il file della chiave, (2) superare la cifratura (indovinare la passphrase, non la chiave). — [GNU Privacy Handbook, "Protecting your private key"](https://www.gnupg.org/gph/en/manual.html)

### Inferences
- Separazione dei compiti: `gpg` decide *cosa* fare (cifrare/firmare), `gpg-agent` custodisce il materiale segreto e la cache delle passphrase, `pinentry` isola l'input della passphrase dal resto del sistema (il segreto non passa mai sulla riga di comando né in file temporanei gestiti da gpg).
- Per l'uso con `pass` (e quindi con gog), la chiave rilevante è quella la cui parte privata sblocca i file `.gpg` dello store: nella pratica è la sottochiave di cifratura, ma `pass init` si riferisce alla chiave tramite l'ID della chiave primaria.

### Gaps
- Layout dettagliato dei file dentro `~/.gnupg` (es. `private-keys-v1.d/`, `pubring.kbx`, permessi 700): non verificato su fonte primaria in questa ricerca (la sezione FILES della man page era oltre il limite di fetch). Da non riportare come fatto senza verifica.

## Perché la passphrase GPG è diversa dalla password keyring gog e dalla password Google?

### Takeaway
Sono tre segreti a tre livelli diversi: la passphrase GPG protegge la chiave privata a riposo su disco; la password del keyring di gog è un *dato* custodito dentro `pass` (un file cifrato con GPG) che gog usa per sbloccare il proprio keyring; la password Google è la credenziale dell'account presso Google e non compare mai in questa catena locale. Nessuna delle tre può sostituire l'altra.

### Cited Findings
- La passphrase serve perché GnuPG cifra la chiave privata su disco con cifratura simmetrica: "That is why you need a passphrase to access the key." Una buona passphrase è "absolutely critical": chi ottiene la chiave privata deve comunque superare questa seconda barriera. — [GNU Privacy Handbook](https://www.gnupg.org/gph/en/manual.html)
- In `pass`, ogni password vive in un file cifrato con `gpg` il cui nome è il titolo della risorsa; tutti i file stanno in `~/.password-store`. Lo schema dati raccomandato: **la password sulla prima riga** del file, metadati (URL, username, risposte a domande segrete) sulle righe successive; `pass -c` copia solo la prima riga. — [pass: The Standard Unix Password Manager](https://www.passwordstore.org/)
- Il comando `pass init "ZX2C4 Password Storage Key"` inizializza lo store legandolo all'ID di una chiave GPG; si può usare la propria chiave GPG standard o una dedicata; si possono specificare più chiavi (team) e chiavi diverse per sottocartelle (`-p`). — [pass: The Standard Unix Password Manager](https://www.passwordstore.org/)
- Il dialogo di inserimento password di `pass` avviene tramite lo standard `gpg-agent`, che "can be configured to stay authenticated for several minutes", perché tutte le password sono cifrate. — [pass: The Standard Unix Password Manager](https://www.passwordstore.org/)

### Inferences
- La catena concettuale completa: **passphrase GPG** (digitata dall'utente nel pinentry) → sblocca la **chiave privata** (tramite gpg-agent) → `pass show gog/keyring` decifra il file e restituisce la prima riga = **password del keyring gog** → passata a gog come variabile ambiente `GOG_KEYRING_PASSWORD` → gog sblocca il suo keyring dove risiede il **refresh token** → scambia il refresh token per un **access token** → chiama le API. Ogni anello usa un segreto diverso per uno scopo diverso.
- La password Google non entra in questa catena: il refresh token è stato ottenuto una tantum con un flusso di autenticazione (dove la password Google è servita, insieme al consenso), ma poi è il token — non la password — a essere custodito e riusato. (Parte gog-specifica: per vincolo di scope non ricercata qui; trattare come inferenza concettuale, non come fatto verificato su gog.)
- Cambiare la passphrase GPG non cambia la password del keyring né la password Google: la prima ri-cifra la chiave privata; le altre due sono dati indipendenti (uno dentro pass, l'altro presso Google).

### Gaps
- Dettagli interni del keyring di gog (formato, dove risiede, come usa esattamente `GOG_KEYRING_PASSWORD`): esclusi per vincolo di scope ("senza duplicare ricerca specifica gog").

## Come funziona command substitution + export e perché evita la history ma non rende segreto l'ambiente?

### Takeaway
`export GOG_KEYRING_PASSWORD="$(pass show gog/keyring)"` esegue `pass` in una subshell, ne cattura stdout e lo assegna a una variabile marcata come *exported*, quindi copiata nell'ambiente di ogni processo figlio lanciato da quella shell. La history salva la riga di comando *come digitata* (che contiene solo il nome del comando, non il segreto), quindi il segreto non finisce nel file di history; però il valore resta in chiaro nell'ambiente del processo, ereditato da tutti i figli e leggibile da processi dello stesso utente via `/proc/<pid>/environ`.

### Cited Findings
- In zsh, i parametri scalari possono avere l'attributo *exported* (`-x`), che "copies them into the process environment, which is then passed from the shell to any new processes that it starts. Exported parameters are called environment variables." — [zsh Parameters, 15.1](https://zsh.sourceforge.io/Doc/Release/Parameters.html)
- L'ambiente è un array di stringhe `name=value` reso disponibile al processo da `execve(2)`; un processo figlio creato con `fork(2)` **eredita una copia** dell'ambiente del padre. La sintassi `NAME=value command` crea la definizione solo nello scope del singolo comando. — [environ(7), Linux man-pages](https://man7.org/linux/man-pages/man7/environ.7.html)
- In zsh l'espansione avviene per passi ordinati: history expansion (solo interattiva), poi alias, poi process/parameter/**command substitution**/arithmetic/brace expansion. La command substitution `$(...)` esegue il comando e ne sostituisce l'output nella riga prima dell'esecuzione. — [zsh Expansion, cap. 14](https://zsh.sourceforge.io/Doc/Release/Expansion.html)
- "Immediately before execution, each command is saved in the history list" — la history registra la riga di comando; le espansioni di history (`!...`) sono l'unica cosa riscritta prima della registrazione ("It is this expanded form that is recorded as the history event"), riferito alle history expansion, non alla command substitution. — [zsh Expansion, 14.1 History Expansion](https://zsh.sourceforge.io/Doc/Release/Expansion.html)
- `/proc/<pid>/environ` contiene l'ambiente iniziale del processo (quello dato a `execve`), separato da byte nulli; l'accesso è regolato da un check ptrace `PTRACE_MODE_READ_FSCREDS` (in pratica: lo stesso utente e root possono leggerlo). Non riflette modifiche successive all'avvio del processo. — [proc_pid_environ(5), Linux man-pages](https://man7.org/linux/man-pages/man5/proc_pid_environ.5.html)

### Inferences
- Perché la history resta pulita: il segreto è prodotto *a runtime* dalla command substitution; nella riga digitata (e quindi nel file di history) compare solo `$(pass show gog/keyring)`. Diverso da `export VAR=segretoletterale`, che scriverebbe il segreto nella history.
- Perché l'ambiente NON è un posto segreto: (1) ogni figlio della shell — e ogni discendente — riceve una copia della variabile; basta un figlio compromesso o loggante per esporla; (2) qualunque processo dello stesso utente può leggere `/proc/<pid>/environ` della shell o dei figli; (3) il valore persiste in memoria per tutta la vita della shell/sessione; (4) l'ambiente può finire in core dump, crash reporter o log diagnostici (inferenza generale nota, non da fonte citata sopra).
- Trade-off accettabile in questo contesto: la variabile serve proprio a passare il segreto da shell a processo figlio (gog), e l'esposizione è limitata all'utente stesso; ma non è equivalente a un canale protetto. Alternativa più stretta, quando il tool la supporta: `GOG_KEYRING_PASSWORD="$(pass show gog/keyring)" gog ...` (forma `NAME=value command`, variabile solo per quel comando — vedi environ(7) sopra), così non resta nell'ambiente della shell interattiva.

### Gaps
- Comportamento specifico zsh sull'exit status di `export VAR="$(cmd)"` quando `cmd` fallisce (la variabile risulta vuota e l'assegnazione può risultare "riuscita"): non verificato su manuale; rilevante per script che si fidano del valore.

## Come si spiegano prompt ripetuti e cache di gpg-agent senza promettere durate non configurate?

### Takeaway
Dopo il primo inserimento, la passphrase resta nella cache di gpg-agent e il prompt non riappare finché la voce non scade. I default compilati sono: `default-cache-ttl` 600 s (timer che si azzera a ogni riuso) e `max-cache-ttl` 7200 s/2 h (scadenza assoluta dalla prima immissione, anche in caso di riuso continuo); per SSH 1800 s e 2 h. Sono però valori di default: l'utente può averli cambiati in `~/.gnupg/gpg-agent.conf`, quindi in un report non si promettono durate senza aver letto la configurazione effettiva.

### Cited Findings
- `--default-cache-ttl n`: "Set the time a cache entry is valid to n seconds. The default is 600 seconds. Each time a cache entry is accessed, the entry's timer is reset." — [Agent Options, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Agent-Options.html)
- `--max-cache-ttl n`: "Set the maximum time a cache entry is valid to n seconds. After this time a cache entry will be expired even if it has been accessed recently... The default is 2 hours (7200 seconds)." — [Agent Options, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Agent-Options.html)
- Varianti SSH: `--default-cache-ttl-ssh` default 1800 s (30 min), `--max-cache-ttl-ssh` default 2 ore. — [Agent Options, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Agent-Options.html)
- I default nel codice sorgente confermano: `DEFAULT_CACHE_TTL (10*60)`, `DEFAULT_CACHE_TTL_SSH (30*60)`, `MAX_CACHE_TTL (120*60)`, `MAX_CACHE_TTL_SSH (120*60)`. — [agent/gpg-agent.c, github.com/gpg/gnupg](https://github.com/gpg/gnupg/blob/master/agent/gpg-agent.c)
- Lettura autorevole del comportamento (risposta accettata, citando il manuale): tutte le voci scadono a `max-cache-ttl` misurato dal primo uso; le voci non riusate scadono a `default-cache-ttl` misurato dall'ultimo uso. Se riusi la chiave entro 10 minuti non re-inserisci la passphrase fino al tetto di 2 ore. Compromesso convenienza/sicurezza: chi accede al dispositivo sbloccato può impersonarti al massimo per la finestra di cache. — [Unix StackExchange, risposta di Stephen Kitt](https://unix.stackexchange.com/questions/793408/what-is-the-difference-and-relation-between-the-default-cache-ttl-and-max)
- Nota di housekeeping: una passphrase in cache "may not be evicted immediately from memory if no client requests a cache operation" (pulizia interna eseguita ogni pochi secondi) — quindi la scadenza non è un evento istantaneo garantito. — [gpg-agent.texi, dev.gnupg.org](https://dev.gnupg.org/source/gnupg/browse/STABLE-BRANCH-2-2/doc/gpg-agent.texi)
- La configurazione si cambia in `gpg-agent.conf` dentro `~/.gnupg` (le opzioni valgono sia da riga di comando che nel file, senza i due trattini). — [Agent Options, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Agent-Options.html)
- Alcuni desktop environment installano un pinentry con **cache esterna** (sblocco unico di tutte le credenziali con una master password); l'opzione `--no-allow-external-cache` dice a pinentry di non usarla. Motivo per cui in alcuni ambienti il prompt può non riapparire affatto indipendentemente dai TTL di gpg-agent. — [Agent Options, GnuPG manual](https://gnupg.org/documentation/manuals/gnupg/Agent-Options.html)
- Modalità di prompt: di default `pinentry-mode ask` (mostra il pinentry quando serve); esistono `cancel`, `error`, `loopback` (passphrase fornita dal chiamante, utile per script). — [gpg-agent.texi, sezione pinentry-mode](https://dev.gnupg.org/source/gnupg/browse/STABLE-BRANCH-2-2/doc/gpg-agent.texi)

### Inferences
- "Il prompt torna ogni tanto" spiegato semplicemente: cache valida finché riusi la chiave entro il TTL di default; dopo `max-cache-ttl` (o se non la usi per `default-cache-ttl`) gpg-agent deve richiedere la passphrase — di qui il pinentry che riappare. I prompt ripetuti NON indicano un problema.
- Regola per il report: citare i default (10 min / 2 h) come *default di fabbrica* e invitare a verificare con `gpgconf --list-options gpg-agent` o leggendo `~/.gnupg/gpg-agent.conf`; mai scrivere "la cache dura X" come promessa.
- Se il pinentry non compare mai anche dopo ore, possibile cache esterna del desktop environment (keyring di sistema): verificare prima di dare la colpa a gpg-agent.

### Gaps
- Output esatto di `gpgconf --list-options gpg-agent` per leggere i TTL effettivi: non verificato su fonte primaria (procedura standard, ma non citata da manuale in questa ricerca).

## Quali pratiche di backup/recovery della chiave GPG sono essenziali?

### Takeaway
Le essenziali sono tre: (1) conservare il certificato di revoca (generato automaticamente alla creazione della chiave in `~/.gnupg/openpgp-revocs.d/`) su supporto sicuro offline; (2) fare un backup della chiave privata (es. `gpg --export-secret-keys --armor`, meglio ancora su carta con `paperkey`) su supporto protetto da scrittura in luogo sicuro; (3) usare una passphrase robusta, perché è la seconda barriera se il file della chiave cade in mani sbagliate. Perdere la chiave privata = non decifrare mai più nulla; perderne il controllo = catastrofe senza revoca.

### Cited Findings
- "Regardless of how you use GnuPG you should store the public key's revocation certificate and a backup of your private key on write-protected media in a safe place" (esempio: CD-ROM in cassetta di sicurezza, in busta sigillata); conservati con più cura della copia d'uso quotidiano. — [GNU Privacy Handbook, "Protecting your private key"](https://www.gnupg.org/gph/en/manual.html)
- "If you lose your private key, then you will no longer be able to decrypt documents encrypted to you in the future or in the past, and you will not be able to make signatures. Losing sole possession of your private key is catastrophic." — [GNU Privacy Handbook](https://www.gnupg.org/gph/en/manual.html)
- Alla creazione con `--generate-key` (e quindi anche `--full-generate-key`): "In addition to the key a revocation certificate is created and stored in the 'openpgp-revocs.d' directory below the GnuPG home directory." — [gpg(1) man page, Arch manual pages](https://man.archlinux.org/man/gpg.1)
- `--export-secret-keys` / `--export-secret-subkeys`: esportano le chiavi segrete su stdout o file; spesso usati con `--armor` "to allow for easy printing of the key for paper backup; however the external tool **paperkey** does a better job of creating backups on paper. Note that exporting a secret key can be a security risk if the exported keys are sent over an insecure channel." Gpg può chiedere la passphrase per l'export. — [gpg(1) man page, Arch manual pages](https://man.archlinux.org/man/gpg.1)
- La revoca è un processo in due fasi: `--generate-revocation` crea solo il certificato; per revocare davvero si importa il certificato sulla chiave e poi si pubblica la chiave revocata (keyserver + invio ai corrispondenti). — [gpg(1) man page, Arch manual pages](https://man.archlinux.org/man/gpg.1)
- Motivo extra per tenere una data di scadenza sulla chiave: "if you lose control of the key and do not have a revocation certificate with which to revoke the key, having an expiration date on the master key ensures that the key will eventually fall into disuse." — [GNU Privacy Handbook](https://www.gnupg.org/gph/en/manual.html)

### Inferences
- Il certificato in `openpgp-revocs.d/` resta nella stessa macchina della chiave: se il disco muore, si perdono chiave *e* revoca. Il backup offline deve includere entrambi.
- Per il contesto gog/pass: perdere la chiave privata GPG senza backup significa perdere l'intero password store di `pass` (tutti i file `.gpg` diventano indecifrabili per sempre), quindi anche la password del keyring gog → refresh token irrecuperabile → da rifare il flusso di autenticazione. Il backup della chiave GPG è il singolo punto che protegge tutta la catena.
- Raccomandazione pratica minima (sintesi delle fonti): copia offline cifrata/cartacea di chiave privata + certificato di revoca, in luogo diverso dal computer; passphrase lunga e memorabile; scadenza sulla chiave come rete di sicurezza se si perde tutto.

### Gaps
- Confronto dettagliato `paperkey` vs export armor integrale: il manuale dice solo che paperkey "does a better job" per backup su carta; dettagli non ricercati.

## Sequenza operativa: gpg --full-generate-key → --list-secret-keys → pass init

### Takeaway
`gpg --full-generate-key` guida con dialoghi interattivi alla creazione di primaria + sottochiave (e crea in automatico il certificato di revoca); poi `gpg --list-secret-keys --keyid-format=long` mostra le chiavi segrete con key ID a 16 caratteri esadecimali, da cui si copia l'ID della primaria (riga `sec`) da passare a `pass init <ID>` per legare lo store a quella chiave.

### Cited Findings
- `--full-generate-key` / `--full-gen-key`: "Generate a new key pair with dialogs for all options. This is an extended version of --generate-key." Con `--generate-key` il certificato di revoca viene creato in `openpgp-revocs.d`. — [gpg(1) man page, Arch manual pages](https://man.archlinux.org/man/gpg.1)
- Flusso tipico dei dialoghi (documentato da GitHub Docs, passi 1-6): scelta tipo di chiave (default ECC sign+encrypt, o RSA), dimensione (es. 4096 per RSA), scadenza (0 = mai, estendibile dopo), conferma, user ID (nome + email), passphrase sicura. — [GitHub Docs, "Generating a new GPG key"](https://docs.github.com/en/authentication/managing-commit-signature-verification/generating-a-new-gpg-key); confermato anche da [ArchWiki GnuPG](https://wiki.archlinux.org/title/GnuPG)
- `--keyid-format {none|short|0xshort|long|0xlong}`: "short" è il tradizionale key ID a 8 caratteri; "long" è "the more accurate (but less convenient) 16-character key ID". — [gpg(1) man page, Arch manual pages](https://man.archlinux.org/man/gpg.1)
- Esempio di output e selezione dell'ID (da GitHub Docs): `gpg --list-secret-keys --keyid-format=long` produce righe `sec 4096R/3AA5C34371567BD2 ...` e `ssb 4096R/4BB6D45482678BE3 ...`; l'ID da copiare è la parte dopo `/` sulla riga `sec` (la primaria), es. `3AA5C34371567BD2`. — [GitHub Docs, "Generating a new GPG key"](https://docs.github.com/en/authentication/managing-commit-signature-verification/generating-a-new-gpg-key)
- ArchWiki: ogni volta che serve un key-id si può usare `--keyid-format=long`; "the key-id is the hexadecimal hash provided on the same line as sec". — [ArchWiki GnuPG](https://wiki.archlinux.org/title/GnuPG)
- `pass init "ZX2C4 Password Storage Key"`: inizializza `~/.password-store` legandolo all'ID della chiave GPG indicato; possibili più chiavi e chiavi per sottocartella. — [pass: The Standard Unix Password Manager](https://www.passwordstore.org/)

### Inferences
- Perché long e non short: 8 caratteri (32 bit) sono collisionabili con attacchi mirati; il formato long (64 bit) è quello raccomandato dalla documentazione pratica corrente (GitHub Docs, ArchWiki) per identificare la chiave da usare. Il fingerprint completo (40 caratteri) è ancora più forte e univoco.
- Sequenza minima riassuntiva per il report: `gpg --full-generate-key` → (dialoghi: tipo, dimensione, scadenza, user ID, passphrase) → `gpg --list-secret-keys --keyid-format=long` → copiare l'ID esadecimale dalla riga `sec` → `pass init <ID>` → `pass insert gog/keyring` (prima riga = password del keyring) → `export GOG_KEYRING_PASSWORD="$(pass show gog/keyring)"`.
- Nella riga `sec .../ID` l'ID è quello della chiave primaria; `ssb` sono le sottochiavi: per `pass init` si usa l'ID della primaria (la sottochiave di cifratura viene selezionata automaticamente da GnuPG).

### Gaps
- Nessuno degno di nota su questa sequenza; le fonti (manuale GnuPG + GitHub Docs + ArchWiki + passwordstore.org) sono concordi.
