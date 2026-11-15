import ast
from pathlib import Path


def is_constant_return(node: ast.AST) -> bool:
    if not isinstance(node, ast.Return):
        return False
    if node.value is None or isinstance(node.value, ast.Constant):
        return True
    return False


def is_only_pass_continue_constant(body: list[ast.stmt]) -> bool:
    for stmt in body:
        if isinstance(stmt, (ast.Pass, ast.Continue)):
            continue
        if is_constant_return(stmt):
            continue
        return False
    return True


def has_raise(body: list[ast.stmt]) -> bool:
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.Raise):
            return True
    return False


def has_record(body: list[ast.stmt]) -> bool:
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.Call):
            func = node.func
            name = ""
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            if "record" in name.lower() or "log" in name.lower() or "append" in name.lower():
                return True
    return False


def test_no_unallowlisted_silent_except():
    repo_root = Path(__file__).resolve().parent.parent
    src_dir = repo_root / "src"
    allowlist_file = Path(__file__).resolve().parent / "silent_except_allowlist.txt"

    assert allowlist_file.exists(), f"Allowlist missing: {allowlist_file}"

    # Parse allowlist
    allowlist = {}
    with open(allowlist_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if " - " in line:
                site, reason = line.split(" - ", 1)
            elif ":" in line:
                parts = line.split(":", 2)
                site = f"{parts[0]}:{parts[1]}"
                reason = parts[2].strip() if len(parts) > 2 else ""
            else:
                site, reason = line, ""
            allowlist[site.strip()] = reason.strip()

    silent_sites = []
    unallowlisted = []

    for py in sorted(src_dir.rglob("*.py")):
        rel_path = py.relative_to(src_dir).as_posix()
        with open(py, "r", encoding="utf-8") as f:
            src = f.read()
            lines = src.splitlines()
            tree = ast.parse(src, filename=str(py))

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                only_pcr = is_only_pass_continue_constant(node.body)
                re_raise = has_raise(node.body)
                records = has_record(node.body)
                is_silent = only_pcr or (not re_raise and not records)

                if is_silent:
                    site_key = f"{rel_path}:{node.lineno}"
                    exc_type = ast.unparse(node.type) if node.type else "bare"
                    line_src = lines[node.lineno - 1].strip() if node.lineno <= len(lines) else ""
                    body_src = "; ".join(lines[b.lineno - 1].strip() for b in node.body if b.lineno <= len(lines))

                    status = "ALLOWLISTED" if site_key in allowlist else "UNALLOWLISTED"
                    reason = allowlist.get(site_key, "N/A")
                    silent_sites.append((site_key, exc_type, status, reason, body_src))

                    if site_key not in allowlist:
                        unallowlisted.append((site_key, exc_type, body_src))

    # Print table of sites
    print("\n" + "=" * 110)
    print(f"{'Site':<45} {'Type':<15} {'Status':<15} {'Reason'}")
    print("-" * 110)
    for site, exc, status, reason, _ in silent_sites:
        print(f"{site:<45} {exc:<15} {status:<15} {reason}")
    print("=" * 110)

    assert not unallowlisted, f"Found {len(unallowlisted)} unallowlisted silent except sites:\n" + "\n".join(
        f"  {s[0]} ({s[1]}): {s[2]}" for s in unallowlisted
    )
