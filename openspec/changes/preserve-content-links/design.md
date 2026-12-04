# Design

## Context

Vedi `proposal.md` per la motivazione. Oggi i link spariscono in due punti:
1. `src/c4a/gmail.py:65` invoca `gog gmail get <tid> --sanitize-content --json`. Il flag `--sanitize-content` di `gog` esegue `sanitizeGmailText`, che rimuove l'HTML e sostituisce tutti gli URL HTTP(S) con `[url removed]`.
2. `src/c4a/core.py:129` usa `DefaultMarkdownGenerator(content_filter=PruningContentFilter())`. In Crawl4AI 0.9.6 `PruningContentFilter`:
   - penalizza i nodi con alta densità di link (`metric_config["link_density"] = True`, peso `0.2`);
   - quando `_prune_tree` entra in un nodo senza `NavigableString` fratelli diretti (`in_sentence == False`, es. `<div><span>Testo</span><a href="...">...</a></div>` o `<ul><li><a href="...">...</a></li></ul>`), valuta il tag `<a>` individualmente, gli assegna uno score `< 0.48` e invoca `node.decompose()`.

## Goals / Non-Goals

**Goals:**
- Mantenere tutti gli URL e i link `[testo](url)` nel corpo markdown delle email scaricate da Gmail (`c4a gmail fetch` e sorgenti `gmail` in `c4a sync`).
- Mantenere il filtro anti-boilerplate `PruningContentFilter` per gli articoli web/RSS impedendogli di eliminare i tag `<a>` o i blocchi/liste di link del contenuto.
- Zero nuove dipendenze esterne (riuso di `CustomHTML2Text` già presente in `crawl4ai` e `base64` della stdlib).

**Non-Goals:**
- Nessuna modifica alla deduplica o normalizzazione URL in `store.py` o all'estrazione link indice in `sources.py`.

## Decisions

### D1 - Configurazione `PruningContentFilter` in `src/c4a/core.py`

In `core._run_cfg(site)`:
```python
cf = PruningContentFilter(preserve_tags=["a"])
cf.metric_config["link_density"] = False
```
- `preserve_tags=["a"]` fa sì che `_is_preserved(node)` restituisca `True` su qualsiasi tag `<a>`, impedendo `node.decompose()` sui link standalone.
- `cf.metric_config["link_density"] = False` evita che `<li>`, `<p>` o `<div>` composti prevalentemente da link vengano eliminati prima ancora di scendere nei figli `<a>`.
- Alternativa scartata: usare `raw_markdown` senza `PruningContentFilter` -> l'utente ha scelto di mantenere il filtro di pruning per continuare a scartare il boilerplate a bassa densità di testo.

### D2 - Rimozione `--sanitize-content` e conversione HTML -> Markdown in `src/c4a/gmail.py`

1. `gog gmail get <tid> --json` viene invocato senza `--sanitize-content`.
2. Estrazione del corpo dal JSON restituito da `gog`:
   - Se `message.payload` contiene una parte MIME `text/html` (codificata in base64url in `body.data`, cercata ricorsivamente in `parts`), oppure se il campo `body` restituito da `gog` contiene markup HTML, il contenuto viene convertito in markdown con `CustomHTML2Text` di `crawl4ai.html2text` (`body_width=0`, `ignore_links=False`, `ignore_images=True`, `single_line_break=True`), producendo link `[testo](url)` puliti.
   - Altrimenti si usa il testo `body` (o `text/plain` dal payload MIME, o `snippet` come ultimo fallback) che senza `--sanitize-content` conserva gli URL HTTP(S) in chiaro.

## Risks / Trade-offs

- [Email HTML con molti link di tracking lunghi] -> `CustomHTML2Text` li formatta come `[testo](url)` standard in markdown; nessun URL viene perso.
- [Blocchi di navigazione con molti link nelle pagine web] -> `excluded_tags=["nav", "header", "footer"]` e `excluded_selector=site.drop` continuano a rimuovere i menu di navigazione prima del `PruningContentFilter`.
