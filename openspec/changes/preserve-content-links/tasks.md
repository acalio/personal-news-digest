# Tasks

## 1. Conservazione link negli articoli web/RSS (`src/c4a/core.py`)

- [x] 1.1 Configurare `PruningContentFilter(preserve_tags=["a"])` con `metric_config["link_density"] = False` in `core._run_cfg` e verificare con unit test in `tests/test_core.py` che link inline, link standalone e liste di link vengano preservati come `[testo](url)` in `fit_markdown`

## 2. Conservazione link nelle email Gmail (`src/c4a/gmail.py`)

- [x] 2.1 Rimuovere `--sanitize-content` da `gog gmail get` in `gmail.fetch_messages`, estrarre e convertire eventuale HTML (`text/html` MIME part o campo `body`) in markdown con `CustomHTML2Text` preservando i link `[testo](url)`, e verificare con unit test in `tests/test_gmail.py` (`uv run python -m pytest tests -q`)
