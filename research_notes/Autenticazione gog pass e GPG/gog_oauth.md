# Autenticazione gog CLI e OAuth 2.0 (gog v0.48.1, WSL)

Note di ricerca del 27 novembre 2026. Versione locale verificata: `gog --version` → `v0.48.1 (44364d31 2026-11-16T05:55:59Z)`; il tag `v0.48.1` esiste nel repo `openclaw/gogcli` (https://api.github.com/repos/openclaw/gogcli/git/refs/tags/v0.48.1). La documentazione su gogcli.sh è generata dal ramo `main`; salvo indicazione, i comportamenti descritti corrispondono anche all'help locale di v0.48.1.

## 1. Quali oggetti e credenziali distinti intervengono e a cosa serve ciascuno?

### Takeaway
Intervengono almeno sei oggetti distinti: Google Cloud project (contenitore con API abilitate e consent screen), OAuth client "Desktop app" (client_id/secret, pubblico), JSON del client scaricato e copiato in locale, refresh token per account (il segreto duraturo, in keyring), access token (breve durata, ~1h), e la password del keyring file (`GOG_KEYRING_PASSWORD`) che protegge solo lo storage locale, non è una credenziale Google.

### Cited Findings
- gog "parla con le API Google come te, usando il tuo Cloud project": setup una tantum = creare progetto su console.cloud.google.com/projectcreate, abilitare le API (Gmail, Calendar, Drive, …), configurare l'OAuth consent screen ("External" + la propria email basta per uso personale), creare un OAuth client di tipo **Desktop app** su console.cloud.google.com/auth/clients e scaricare il JSON — [Quickstart gog](https://gogcli.sh/quickstart.html)
- Le app Desktop sono "public client": non possono mantenere segreti; il client secret non è trattato come segreto; Google richiede PKCE — [Google, OAuth 2.0 for Desktop Apps](https://developers.google.com/identity/protocols/oauth2/native-app)
- `gog auth credentials <file.json>` copia il JSON del client nella config per-utente (`$XDG_CONFIG_HOME/gogcli/` o equivalente) con permessi `0600` — [Quickstart gog](https://gogcli.sh/quickstart.html)
- File credenziali di default: `$(os.UserConfigDir())/gogcli/credentials.json`; client nominati: `credentials-<client>.json`; i token sono archiviati per client con chiave `token:<client>:<email>` — [OAuth Clients — gog](https://gogcli.sh/auth-clients.html)
- `gog auth add <email> --services ...` apre il browser, l'utente concede gli scope, gog archivia un **refresh token** nel keyring di OS (Keychain macOS, Secret Service Linux, Credential Manager Windows) — [Quickstart gog](https://gogcli.sh/quickstart.html)
- Flag globale `--access-token` / `GOG_ACCESS_TOKEN`: usa un access token fornito direttamente, "bypasses stored refresh tokens; token expires in ~1h" (confermato da help locale v0.48.1) — [`gog auth keyring` command page](https://gogcli.sh/commands/gog-auth-keyring.html)
- La risposta di scambio codice contiene `access_token`, `expires_in` (secondi), `refresh_token` (sempre restituito per installed app), `scope`, `token_type=Bearer` — [Google, Desktop Apps step 5](https://developers.google.com/identity/protocols/oauth2/native-app)
- Il keyring è implementato con la libreria `github.com/99designs/keyring`; backend: macOS Keychain, Linux Secret Service (GNOME Keyring/KWallet), Windows Credential Manager; se nessun keychain OS è disponibile (es. Linux/WSL/container) fallback a store su file cifrato con possibile richiesta di password; per run non interattivi serve `GOG_KEYRING_PASSWORD` — [README gogcli, sezione Security](https://github.com/openclaw/gogcli)
- Tabella completa servizi → API → scope (es. gmail: `gmail.modify`, `gmail.settings.basic`, `gmail.settings.sharing`; drive: `auth/drive`); set di default `user`/`all-user` esclude `ads`; servizi espliciti opt-in: `adsense`, `ads`, `photospicker`; servizi solo Workspace/service-account: `admin`, `groups`, `keep` — [README gogcli, Supported OAuth services](https://github.com/openclaw/gogcli)

### Inferences
- La password del keyring file (`GOG_KEYRING_PASSWORD`) e l'eventuale password GPG di `pass` usata per iniettarla sono credenziali locali di terzo livello: proteggono la confidentiality at-rest dei refresh token, ma non sono mai inviate a Google.
- Il "login" di gog non autentica gog presso Google come app di terze parti centralizzata: ogni utente porta il proprio Cloud project e il proprio OAuth client, quindi quota e schermata di consenso sono per-utente.

### Gaps
- Struttura interna esatta del file keyring cifrato (formato 99designs/keyring `file` backend: AES + jwe-like) non documentata nelle fonti gog ufficiali; dettagli nel package `secrets` (fonte secondaria DeepWiki, non verificata su v0.48.1).

## 2. Sequenza tecnica da `gog login`/`gog auth add` alla chiamata API autenticata

### Takeaway
Flusso authorization code con PKCE S256 e redirect loopback: gog apre il browser su accounts.google.com, riceve il codice su un listener locale, lo scambia su oauth2.googleapis.com/token per access+refresh token, archivia il refresh token nel keyring, e alle chiamate successive rinnova l'access token via POST grant_type=refresh_token prima di chiamare l'API con header `Authorization: Bearer`.

### Cited Findings
- In v0.48.1 esistono due alias distinti: `gog login <email>` (top-level) = alias di `gog auth add` ("Authorize and store a refresh token", con `--manual`, `--remote`, `--services`, `--force-consent`), mentre `gog auth login` = alias di `gog auth manage` (gestore account interattivo nel browser) — help locale `gog --help` / `gog login --help` su v0.48.1 (44364d31); confermato nel sorgente: `Manage ... name:"manage" ... aliases:"login"` in [internal/cmd/auth.go @ v0.48.1](https://github.com/openclaw/gogcli/blob/v0.48.1/internal/cmd/auth.go); il quickstart conferma per `auth login`: "is an alias of this browser-based account manager" — [Quickstart gog](https://gogcli.sh/quickstart.html)
- `gog auth you@gmail.com` è shorthand di `gog auth add you@gmail.com` — [README gogcli, Quick start](https://github.com/openclaw/gogcli)
- "Installed-app authorization uses S256 PKCE"; flussi browser, manual, remote e account-manager usano tutti S256 PKCE; completare un flusso manual/remote con lo stesso `GOG_HOME` e `--client` che ha generato l'URL — [Quickstart](https://gogcli.sh/quickstart.html) e [OAuth Clients — migration notes](https://gogcli.sh/auth-clients.html)
- Flusso Google documentato: (1) genera code_verifier/code_challenge S256; (2) GET su `https://accounts.google.com/o/oauth2/v2/auth` con client_id, redirect_uri loopback `http://127.0.0.1:port`, response_type=code, scope, state, code_challenge; (3) consenso utente; (4) risposta con authorization code al listener loopback; (5) POST su `https://oauth2.googleapis.com/token` con grant_type=authorization_code + code_verifier → access token + refresh token — [Google, OAuth 2.0 for Desktop Apps](https://developers.google.com/identity/protocols/oauth2/native-app)
- Il metodo redirect raccomandato per app desktop macOS/Linux/Windows è il loopback IP address; il copy/paste manuale OOB è deprecato/dismesso da Google — [Google, Desktop Apps, App redirect methods](https://developers.google.com/identity/protocols/oauth2/native-app)
- gog headless: `--manual` (stampa URL, l'utente incolla l'URL di redirect loopback dalla barra del browser) oppure `--remote --step 1` / `--step 2` per run splittati su server; timeout default flussi manuali 5 minuti — [Quickstart](https://gogcli.sh/quickstart.html) e [`gog auth add` flags](https://gogcli.sh/commands/gog-auth-add.html)
- Chiamata API: access token in header `Authorization: Bearer` (preferito rispetto a query param); refresh: POST su `oauth2.googleapis.com/token` con grant_type=refresh_token — [Google, Desktop Apps, "Call Google APIs" e "Refresh an access token"](https://developers.google.com/identity/protocols/oauth2/native-app)
- `gog auth setup <email> --gcloud-project ... --enable-apis --open-console` guida il provisioning gcloud; con `--credentials <json> --login` archivia il client e avvia l'autorizzazione; `--dry-run --json --no-input` ispeziona il piano senza effetti — [Quickstart gog](https://gogcli.sh/quickstart.html)

### Inferences
- Su WSL il flusso standard funziona perché il listener loopback è nella stessa macchina WSL e il browser Windows può raggiungere 127.0.0.1 (localhost forwarding WSL2); in caso contrario resta `--manual`.
- "Login" in gog copre due operazioni diverse: `gog login`/`auth add` (effettivo grant OAuth con scope, default `--services user`) e `gog auth login`/`auth manage` (console browser per gestire account e default). Non esiste un sign-in senza scope di servizio.

### Gaps
- Porta loopback specifica e path callback di default usati da gog v0.48.1 non documentati nelle pagine lette (help mostra `--listen-addr` e `--redirect-host`/`--redirect-uri` come override ma non il default esatto).

## 3. Perché su WSL il backend file può chiedere la password a ogni processo

### Takeaway
Su Linux/WSL senza Secret Service attivo (D-Bus/GNOME Keyring), `auto` ricade sul backend file cifrato; il backend file non ha un daemon che tenga la chiave in memoria, quindi ogni nuovo processo gog deve risolvere la password: da `GOG_KEYRING_PASSWORD` se presente, altrimenti prompt TTY interattivo a ogni invocazione, altrimenti errore in contesto non interattivo.

### Cited Findings
- "If no OS keychain backend is available (e.g., Linux/WSL/container), keyring can fall back to an encrypted on-disk store and may prompt for a password; for non-interactive runs set `GOG_KEYRING_PASSWORD`" — [README gogcli, Security/Credential Storage](https://github.com/openclaw/gogcli)
- Su Linux headless senza sessione D-Bus, `auto` forza il backend file: "`auto` qualifies on headless Linux without a D-Bus session, where `gog` forces the file backend"; impostare `DBUS_SESSION_BUS_ADDRESS=disabled:` impedisce alla libreria keyring di lanciare un session bus all'avvio — [Paths and State — gog](https://gogcli.sh/paths.html)
- Risoluzione password backend file, in ordine: 1) env `GOG_KEYRING_PASSWORD`; 2) prompt interattivo se TTY; 3) errore se nessuna delle due — [DeepWiki, secrets package (fonte secondaria su steipete/gogcli)](https://deepwiki.com/steipete/gogcli/6.3-secrets-package)
- Precedenza selezione backend: 1) env `GOG_KEYRING_BACKEND`; 2) `keyring_backend` in `config.json`; 3) default `auto`. `gog auth keyring` senza argomenti mostra backend, sorgente (env/config/default) e path; `gog auth keyring file|keychain|auto` scrive `keyring_backend` in config.json — [auth_keyring.go su main](https://github.com/openclaw/gogcli/blob/main/internal/cmd/auth_keyring.go) e [Paths and State](https://gogcli.sh/paths.html)
- Errore tipico da password divergenti tra shell/servizi: `aes.KeyUnwrap(): integrity check failed`; causa usuale: shell/servizi/agent diversi usano `GOG_KEYRING_PASSWORD` diversi sugli stessi file cifrati; diagnosi con `gog auth doctor` — [README gogcli (sezione riportata nei risultati, v0.15.0)](https://github.com/openclaw/gogcli/tree/v0.15.0)
- Issue #130: su Linux il salvataggio del token poteva bloccarsi su SecretService/D-Bus dopo OAuth completato; workaround `GOG_KEYRING_BACKEND=file GOG_KEYRING_PASSWORD=...`; fix su main in commit 4d585b1 con timeout e hint di recovery — [Issue #130](https://github.com/openclaw/gogcli/issues/130)
- Rotazione password senza riautorizzare: `gog auth rekey <outdir>` con `GOG_KEYRING_PASSWORD` + `GOG_KEYRING_NEW_PASSWORD`, scrive copia verificata; non installa l'output nel keyring live (spostamento manuale) — [Paths and State](https://gogcli.sh/paths.html)
- `GOG_KEYRING_SERVICE_NAME` cambia il namespace del keyring (default `gogcli`) — [README gogcli](https://github.com/openclaw/gogcli)

### Inferences
- "Chiede la password a ogni processo" è la proprietà strutturale del backend file di 99designs/keyring: nessun agent/daemon sbloccato (a differenza di gpg-agent o GNOME Keyring), quindi il costo di sblocco è per-processo. L'unica via per evitarlo è esportare la variabile d'ambiente (con i rischi connessi) o usare un wrapper che la inietta da un secret store (es. `pass`, come fa il wrapper del progetto c4a).
- La docs sconsigliano esplicitamente di mettere `GOG_KEYRING_PASSWORD` in `.zshrc`/profili/docs: "inject it from your CI secret store or session environment only" — coerente con il pattern `pass show ... | env`.

### Gaps
- Nessuna fonte ufficiale gog trovata che descriva esplicitamente WSL2 (con o senza WSLg/dbus) caso per caso; il comportamento è dedotto dalle sezioni "Linux/WSL/container" del README e "headless Linux" di paths.html.

## 4. Riautenticazione, aggiunta servizi/scope, logout e revoca

### Takeaway
La riautenticazione si fa con `gog auth add <email>` preservando servizi e scope-mode precedenti (visibili in `gog auth list --json`), con `--force-consent` per ottenere un nuovo refresh token; in v0.48.1 non esiste un comando `logout`: la rimozione locale è `gog auth remove <email>` (o `gog auth tokens delete`), mentre la revoca lato Google è un'operazione separata (myaccount.google.com/permissions o endpoint revoke) che invalida i token per l'intero progetto.

### Cited Findings
- Per `invalid_grant`: "reauthorize the same account and client with `gog --client <client> auth add <email>`, preserving the services and scopes shown by `gog auth list --json`" — [OAuth Clients — Token errors](https://gogcli.sh/auth-clients.html)
- Attenzione: "A bare `auth add --force-consent` uses the default service selection; it does not automatically restore the previous grant. For example, a Gmail read-only grant needs `--services gmail --gmail-scope readonly --force-consent`" — [Quickstart](https://gogcli.sh/quickstart.html)
- Scope-mode disponibili su `auth add`: `--gmail-scope full|readonly|send|read-send`, `--drive-scope full|readonly|file`, `--photos-scope readonly|append`, `--extra-scopes` per URI arbitrari, `--readonly` globale che richiede scope OAuth read-only — [`gog auth add` command page](https://gogcli.sh/commands/gog-auth-add.html)
- Help locale v0.48.1: sottocomandi `auth` presenti: setup, credentials, add, import, services, list, doctor, alias, status, keyring, rekey, remove, tokens (list/delete/export/import), manage (login), service-account, keep. Nessun `logout` né `revoke` — help locale `gog auth --help` su v0.48.1 (44364d31)
- `gog auth remove <email>` = "Remove a stored refresh token" (help locale e [command page](https://gogcli.sh/commands/gog-auth-remove.html)); `gog auth tokens list` mostra le chiavi senza decifrare, `tokens delete <email>` cancella, `tokens export/import` spostano token tra keyring — help locale v0.48.1
- `gog auth list --check` verifica che i token siano utilizzabili (individua token revocati/scaduti); `gog auth doctor [--check]` diagnostica keyring/password drift e fallimenti di refresh token — [README gogcli](https://github.com/openclaw/gogcli)
- `gog auth doctor` esce con successo anche se emette un report con check falliti; per gating serve il predicato JSON (`--json` + jq) — [Install — Headless agents and systemd](https://gogcli.sh/install.html)
- Revoca lato Google: l'utente revoca da myaccount.google.com/permissions; la revoca programmatica è POST su `https://oauth2.googleapis.com/revoke?token=...`; "Revocation removes all OAuth 2.0 scopes previously granted to a project, invalidating any issued access or refresh tokens for all clients registered under that project" — [Google, Desktop Apps, Token revocation](https://developers.google.com/identity/protocols/oauth2/native-app)
- `invalid_grant` al refresh: token scaduto o invalidato → riautenticare l'utente — [Google, Desktop Apps, errori](https://developers.google.com/identity/protocols/oauth2/native-app)
- `gog auth import --email=...`: importa non interattivamente un refresh token esistente (utile per provisioning); `gog auth credentials list` mostra i file credenziali archiviati — [command index `gog auth`](https://gogcli.sh/commands/gog-auth.html)

### Inferences
- `auth remove` è una cancellazione locale: la descrizione ("Remove a stored refresh token") e l'assenza di qualsiasi menzione di revoca nelle docs indicano che il grant lato Google resta valido fino a scadenza/revoca; per negare davvero l'accesso bisogna revocare da Google (account settings o endpoint revoke). Attenzione al punto Google: la revoca invalida i token di **tutti i client del progetto**, non solo quello di gog sulla macchina.
- Aggiungere un servizio (es. da gmail a gmail,calendar) = nuovo `auth add` con la lista completa desiderata: gli scope-mode non dichiarati tornano al default, quindi la lista va sempre ripresa da `auth list --json`.

### Gaps
- Non verificato nel codice sorgente di v0.48.1 se `auth remove`/`tokens delete` tenti anche una chiamata di revoca a Google prima di cancellare localmente (le docs non la menzionano; ricerca codice GitHub non accessibile senza auth). Assunto "solo locale" come inferenza dalla descrizione ufficiale.

## 5. Quali affermazioni sulla durata dei token sono supportate dalle fonti

### Takeaway
Confermato da fonte Google ufficiale: un progetto con consent screen External e publishing status "Testing" riceve refresh token che scadono dopo 7 giorni (salvo scope limitati a nome/email/profilo). Access token ~1 ora. I refresh token smettono di funzionare anche per: revoca utente, 6 mesi di inutilizzo, cambio password con scope Gmail, superamento limiti di numero (100 per account per client), time-based access, policy admin.

### Cited Findings
- "A Google Cloud Platform project with an OAuth consent screen configured for an external user type and a publishing status of 'Testing' is issued a refresh token expiring in 7 days, unless the only OAuth scopes requested are a subset of name, email address, and user profile (userinfo.email, userinfo.profile, openid o equivalenti OIDC)" — [Google, Using OAuth 2.0 to Access Google APIs — Refresh token expiration](https://developers.google.com/identity/protocols/oauth2#expiration)
- Altre cause di morte del refresh token: revoca accesso da parte dell'utente; 6 mesi di inutilizzo; cambio password utente se il token contiene scope Gmail; superamento del numero massimo di refresh token live; time-based access scaduto; admin che imposta servizi a Restricted (`admin_policy_enforced`); session-length policy GCP — [Google, stessa pagina](https://developers.google.com/identity/protocols/oauth2#expiration)
- Limite: 100 refresh token per Google Account per OAuth client ID; oltre, il più vecchio viene invalidato senza preavviso; esiste anche un limite più ampio cross-client per utente — [Google, stessa pagina](https://developers.google.com/identity/protocols/oauth2#expiration)
- Access token: "periodically expire"; esempio Google `expires_in: 3920` (~65 min); flag gog: "token expires in ~1h" — [Google, Desktop Apps](https://developers.google.com/identity/protocols/oauth2/native-app) e [`gog auth keyring` flags](https://gogcli.sh/commands/gog-auth-keyring.html)
- Workaround documentato da gog per la scadenza settimanale: in console.cloud.google.com/auth/audience → **Publish app** → Confirm (porta l'app "In production" senza sottoporla a verifica); se già autorizzato in Testing, rieseguire `gog auth add` con gli stessi servizi e `--force-consent`. App personali non verificate possono restare In production, ma scope sensibili mostrano un warning e vale il cap lifetime di 100 utenti — [Quickstart gog](https://gogcli.sh/quickstart.html), che rimanda a [expiration rules Google](https://developers.google.com/identity/protocols/oauth2#expiration) e [unverified-app limits](https://support.google.com/cloud/answer/7454865)
- "Refresh tokens are valid until the user revokes access or the refresh token expires"; per le installed app il refresh token è sempre restituito — [Google, Desktop Apps step 5](https://developers.google.com/identity/protocols/oauth2/native-app)

### Inferences
- Per un utente gog personale (progetto proprio, consent External): se lasci l'app in "Testing" devi rifare `gog auth add` ogni 7 giorni; pubblicare l'app (Publish app) elimina la scadenza a 7 giorni pur restando "unverified" (warning in consent screen, cap 100 utenti — irrilevante per uso singolo).
- L'errore runtime atteso alla scadenza del refresh token è `invalid_grant` al momento del refresh; `gog auth list --check` / `auth doctor --check` lo intercettano prima.

### Gaps
- La durata esatta dell'access token emesso per i client Desktop di gog non è un valore garantito documentato (Google mostra esempi ~1h; gog dichiara "~1h"): trattare "~1 ora" come indicativo, non contrattuale.
