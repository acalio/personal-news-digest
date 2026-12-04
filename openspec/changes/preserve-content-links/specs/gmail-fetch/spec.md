# Spec Delta

## MODIFIED Requirements

### Requirement: Formato markdown per ogni email

Per ogni email il sistema SHALL stampare oggetto come heading H1, mittente e data come metadati in grassetto, corpo convertito in markdown preservando URL e link `[testo](url)`, e un separatore `---` tra email consecutive.

#### Scenario: Rendering email singola

- **WHEN** il sistema ha recuperato un'email con Subject, From, Date e corpo
- **THEN** stdout contiene `# <Subject>`, riga `**From:** <From>`, riga `**Date:** <Date>`, corpo, e riga `---`

#### Scenario: Link e URL preservati nel corpo

- **WHEN** il corpo dell'email contiene link HTML `<a href="https://example.com">Articolo</a>` o URL HTTP(S) in chiaro
- **THEN** il corpo markdown conserva gli URL e formatta i link HTML come `[Articolo](https://example.com)` senza sostituirli con `[url removed]`

#### Scenario: Nessun allegato incluso

- **WHEN** un'email contiene allegati
- **THEN** il corpo markdown non include allegati né riferimenti ad essi
