"""Batch source synchronization with watermark persistence and isolated failures."""
import sys, time
from pathlib import Path
from .sites import ConfigError, load_sites
from .sources import SOURCES, Source, _acquire_urls, load_sources
from .store import get_watermark, load_ledger, set_watermark


async def sync_all(
    *,
    only_sources=(),
    extra_urls=(),
    sources=None,
    sites=None,
    root: Path | None = None,
    concurrency: int = 4,
    log=lambda m: print(m, file=sys.stderr),
) -> list[Path]:
    sources = load_sources() if sources is None else sources
    sites = load_sites() if sites is None else sites
    for name in only_sources:
        if name not in sources:
            raise ConfigError(f"unknown source '{name}'; configured: {', '.join(sources)}")
    selected = [sources[n] for n in (only_sources or sources)]
    ledger = load_ledger(root)
    saved: list[Path] = []
    for src in selected:
        run_ts = int(time.time())
        wm = get_watermark(src.name, root)
        _, fn = SOURCES[src.type]
        try:
            paths = await fn(src, watermark=wm, ledger=ledger, sites=sites, root=root, concurrency=concurrency, log=log)
            set_watermark(src.name, run_ts, root)
            saved.extend(paths)
        except Exception as e:
            log(f"[{src.name}] error: {e}")
    if extra_urls:
        manual = Source(name="manual", type="web", max_items=len(extra_urls))
        saved.extend(await _acquire_urls(manual, [(u, "") for u in extra_urls], ledger=ledger, sites=sites, root=root, concurrency=concurrency, log=log))
    return saved
