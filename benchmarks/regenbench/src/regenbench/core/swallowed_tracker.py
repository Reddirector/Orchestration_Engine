import collections
import json
from pathlib import Path
from typing import Optional

_counts = collections.defaultdict(lambda: collections.defaultdict(int))
_current_workdir: Optional[Path] = None


def set_workdir(workdir: Path | str | None) -> None:
    global _current_workdir
    if workdir:
        _current_workdir = Path(workdir)


def get_current_workdir() -> Optional[Path]:
    return _current_workdir


def record_swallowed(site: str, exc: Exception, workdir: Optional[Path] = None) -> None:
    wd = workdir or _current_workdir
    exc_name = type(exc).__name__
    _counts[site][exc_name] += 1
    if wd:
        flush(wd)


def flush(workdir: Optional[Path] = None) -> None:
    wd = workdir or _current_workdir
    if not wd:
        return
    out_file = wd / "swallowed_exceptions.json"
    existing = {}
    if out_file.exists():
        try:
            existing = json.loads(out_file.read_text())
        except Exception:
            existing = {}
    for site, excs in _counts.items():
        if site not in existing:
            existing[site] = {}
        for exc_name, count in excs.items():
            existing[site][exc_name] = existing[site].get(exc_name, 0) + count
    out_file.write_text(json.dumps(existing, indent=2))
