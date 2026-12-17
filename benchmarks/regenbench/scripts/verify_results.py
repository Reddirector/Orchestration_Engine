import collections
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


def check_a(repo_root: Path, summary_dir: Path, config_path: Path) -> tuple[bool, str]:
    if not config_path.exists():
        return False, f"Config missing: {config_path}"

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)["eval_matrix"]

    expected_cells = set()
    # Core guards
    for g in cfg["core_guards"]:
        for cp in cfg["crash_points"]:
            for d in cfg["core_drifts"]:
                expected_cells.add((g, cp, d))
        for d in cfg["cp_b2_drifts"]:
            expected_cells.add((g, "CP-B2", d))
        for n in cfg["cp_b2_controls"]:
            expected_cells.add((g, "CP-B2", n))

    # Workaround guards
    for g in cfg.get("workaround_guards", []):
        for cp in cfg.get("workaround_crash_points", []):
            for d in cfg.get("core_drifts", []):
                expected_cells.add((g, cp, d))
        for d in cfg.get("workaround_drifts", []):
            expected_cells.add((g, "CP-B2", d))

    expected_cell_count = len(expected_cells)
    expected_rows_per_cell = len(cfg["scenarios"]) * int(cfg["seeds"])
    expected_total_rows = expected_cell_count * expected_rows_per_cell

    full_results_path = summary_dir / "full_results.jsonl"
    if not full_results_path.exists():
        return False, f"Missing {full_results_path}"

    seen_run_ids = set()
    cell_counts = collections.defaultdict(int)
    total_rows = 0

    with open(full_results_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            total_rows += 1
            rec = json.loads(line)
            run_id = rec.get("run_id")
            if not run_id:
                return False, f"full_results.jsonl line {line_no} missing run_id"
            if run_id in seen_run_ids:
                return False, f"Duplicate run_id {run_id} in full_results.jsonl line {line_no}"
            seen_run_ids.add(run_id)

            key = (rec["guard_id"], rec["crash_point"], rec["drift_type"])
            cell_counts[key] += 1

    if total_rows != expected_total_rows:
        return False, f"full_results.jsonl row count {total_rows} != expected {expected_total_rows}"

    if len(cell_counts) != expected_cell_count:
        return False, f"full_results.jsonl cell count {len(cell_counts)} != expected {expected_cell_count}"

    for cell, count in cell_counts.items():
        if count != expected_rows_per_cell:
            return False, f"Cell {cell} has {count} rows != expected {expected_rows_per_cell}"

    # Check d2_split_results.jsonl
    expected_d2_rows = sum(1 for _, cp, d in expected_cells if d in ("D2a", "D2b")) * expected_rows_per_cell
    d2_path = summary_dir / "d2_split_results.jsonl"
    if d2_path.exists():
        d2_ids = set()
        with open(d2_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rid = json.loads(line).get("run_id")
                    if rid in d2_ids:
                        return False, f"Duplicate run_id {rid} in d2_split_results.jsonl"
                    d2_ids.add(rid)
        if len(d2_ids) != expected_d2_rows:
            return False, f"d2_split_results.jsonl row count {len(d2_ids)} != {expected_d2_rows}"

    # Check d6_results.jsonl
    expected_d6_rows = sum(1 for _, cp, d in expected_cells if d == "D6") * expected_rows_per_cell
    d6_path = summary_dir / "d6_results.jsonl"
    if d6_path.exists():
        d6_ids = set()
        with open(d6_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rid = json.loads(line).get("run_id")
                    if rid in d6_ids:
                        return False, f"Duplicate run_id {rid} in d6_results.jsonl"
                    d6_ids.add(rid)
        if len(d6_ids) != expected_d6_rows:
            return False, f"d6_results.jsonl row count {len(d6_ids)} != {expected_d6_rows}"

    return True, f"{expected_cell_count} cells, {expected_total_rows} total rows, all run_ids unique"


def check_b(repo_root: Path, summary_dir: Path) -> tuple[bool, str]:
    if str(repo_root / "scripts") not in sys.path:
        sys.path.insert(0, str(repo_root / "scripts"))
    from make_readme_tables import check_consistency, load_committed_records
    records = load_committed_records(summary_dir)
    violations = check_consistency(records)
    if violations:
        return False, f"{len(violations)} consistency violations found: {violations[0]}"
    return True, f"0 violations across {len(records)} records"


def check_c(summary_dir: Path) -> tuple[bool, str]:
    audit_path = summary_dir / "exception_audit.jsonl"
    if not audit_path.exists():
        return False, f"Missing {audit_path}"

    halt_classes = {"DuplicateInFlightError", "EffectInDoubt", "KeyConflict"}
    allowlist_exceptions = {("ReadError", "CP-B1"): "mock server connection dropped at CP-B1"}

    non_halt_counts = collections.Counter()
    with open(audit_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            exc = rec.get("exception_class")
            cp = rec.get("crash_point")

            if exc is None or exc == "None":
                continue
            if exc in halt_classes:
                continue

            pair = (exc, cp)
            if pair in allowlist_exceptions:
                non_halt_counts[pair] += 1
            else:
                return False, f"Unallowlisted exception {exc} at {cp} on line {line_no}"

    allowlist_summary = ", ".join(f"{k[0]} at {k[1]}: {v}" for k, v in non_halt_counts.items())
    return True, f"only halts and allowlisted exceptions present ({allowlist_summary})"


def check_d(repo_root: Path) -> tuple[bool, str]:
    readme_path = repo_root / "README.md"
    if not readme_path.exists():
        return False, f"README missing at {readme_path}"

    with tempfile.NamedTemporaryFile("w+", suffix=".md", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        cmd = [sys.executable, str(repo_root / "scripts" / "make_readme_tables.py"), "--output", str(tmp_path)]
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo_root))
        if res.returncode != 0:
            return False, f"make_readme_tables.py failed: {res.stderr}"

        diff_res = subprocess.run(
            ["diff", "-u", str(readme_path), str(tmp_path)],
            capture_output=True,
            text=True,
        )
        if diff_res.returncode != 0:
            return False, f"README tables differ from script output:\n{diff_res.stdout[:400]}"
    finally:
        if tmp_path.exists():
            tmp_path.unlink()

    return True, "README equals make_readme_tables.py output"


def check_e(repo_root: Path) -> tuple[bool, str]:
    cmd = [
        "grep", "-rniE", "first|confirmed|eliminates|novel",
        str(repo_root / "docs"),
        str(repo_root / "README.md"),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0:
        matches = res.stdout.strip().splitlines()
        return False, f"found {len(matches)} matches: {matches[:3]}"
    return True, "no forbidden words in docs/ or README.md"


def check_f(repo_root: Path) -> tuple[bool, str]:
    cmd = ["git", "diff", "--name-only", "main..HEAD"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo_root))
    if res.returncode != 0:
        return False, f"git diff failed: {res.stderr}"

    outside = [
        line.strip()
        for line in res.stdout.splitlines()
        if line.strip() and not line.strip().startswith("benchmarks/regenbench/")
    ]
    if outside:
        return False, f"files modified outside benchmarks/regenbench/: {outside}"
    return True, "0 files modified outside benchmarks/regenbench/"


def check_g(repo_root: Path) -> tuple[bool, str]:
    # Check if tag gold-v1 exists
    res = subprocess.run(
        ["git", "rev-parse", "-q", "--verify", "refs/tags/gold-v1"],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
    )
    if res.returncode != 0 or not res.stdout.strip():
        return (
            False,
            "GOLD NOT FROZEN (git tag gold-v1 does not exist; expected failure until human labels are completed and gold-v1 is tagged)",
        )

    diff_res = subprocess.run(
        ["git", "diff", "--quiet", "gold-v1", "--", "tests/gold"],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
    )
    if diff_res.returncode != 0:
        return False, "gold files differ from gold-v1 tag"

    return True, "gold files match gold-v1 tag"


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"
    config_path = repo_root / "experiments" / "configs" / "reproducible_eval.yaml"

    checks = [
        ("a", "Results file rows vs reproducible_eval.yaml", lambda: check_a(repo_root, summary_dir, config_path)),
        ("b", "Non-mutated drift vs D0 distribution", lambda: check_b(repo_root, summary_dir)),
        ("c", "Exception audit halts and allowlist", lambda: check_c(summary_dir)),
        ("d", "README tables equal make_readme_tables.py", lambda: check_d(repo_root)),
        ("e", "Forbidden-word grep", lambda: check_e(repo_root)),
        ("f", "Git diff confined to benchmarks/regenbench/", lambda: check_f(repo_root)),
        ("g", "Gold file frozen tag gold-v1", lambda: check_g(repo_root)),
    ]

    all_passed = True
    print("=" * 80)
    print("REGENBENCH VERIFICATION RESULTS")
    print("=" * 80)

    for letter, desc, fn in checks:
        passed, msg = fn()
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"[{status}] check {letter} ({desc}): {msg}")

    print("=" * 80)
    if all_passed:
        print("ALL VERIFY CHECKS PASSED")
        sys.exit(0)
    else:
        print("VERIFY FAILED")
        sys.exit(1)


if __name__ == "__main__":
    main()
