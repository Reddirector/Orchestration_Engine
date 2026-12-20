from __future__ import annotations

import re
from pathlib import Path

from orchestration_engine import WorkflowStatus


def test_readme_quickstart_executes() -> None:
    readme_path = Path(__file__).resolve().parent.parent / "README.md"
    content = readme_path.read_text(encoding="utf-8")
    match = re.search(
        r"## Quickstart\s+```python\n(.*?)```",
        content,
        flags=re.DOTALL,
    )
    assert match is not None, "Could not find Python Quickstart block in README.md"
    code = match.group(1)
    namespace: dict[str, object] = {}
    exec(compile(code, str(readme_path), "exec"), namespace)
    assert namespace.get("status") == WorkflowStatus.SUCCEEDED
