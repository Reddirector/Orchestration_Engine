#!/usr/bin/env python3
import datetime
import hashlib
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd: list[str], cwd: Path) -> tuple[int, str]:
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd))
    out = res.stdout + ("\n" + res.stderr if res.stderr else "")
    return res.returncode, out.strip()


def get_summary_files_info(summary_dir: Path) -> list[tuple[str, int, str]]:
    info = []
    for p in sorted(summary_dir.glob("*")):
        if p.is_file():
            line_count = 0
            with open(p, "rb") as f:
                for _ in f:
                    line_count += 1
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            info.append((p.name, line_count, sha))
    return info


def main():
    bench_dir = Path(__file__).resolve().parent.parent
    root_dir = bench_dir.parent.parent
    summary_dir = bench_dir / "experiments" / "summary"
    reports_dir = bench_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_file = reports_dir / f"verify_{timestamp}.md"

    # Git metadata
    _, git_head = run_cmd(["git", "rev-parse", "HEAD"], bench_dir)
    _, git_status = run_cmd(["git", "status", "--short"], bench_dir)

    # Test suites
    root_code, root_test_out = run_cmd(["uv", "run", "pytest", "-q", "tests"], root_dir)
    bench_code, bench_test_out = run_cmd(["uv", "run", "pytest", "-q", "tests"], bench_dir)

    # Step 2: Gold test
    gold_code, gold_out = run_cmd(["uv", "run", "pytest", "-s", "tests/test_mode_m_gold.py"], bench_dir)

    # Step 3: Silent except test
    except_code, except_out = run_cmd(["uv", "run", "pytest", "-s", "tests/test_no_silent_except.py"], bench_dir)

    # Step 4: Verification script
    verify_code, verify_out = run_cmd(["uv", "run", "python", "scripts/verify_results.py"], bench_dir)

    # Files summary
    files_info = get_summary_files_info(summary_dir)

    content = []
    content.append(f"# Verification Report - {timestamp}\n")
    content.append(f"- **Git HEAD**: `{git_head}`")
    content.append(f"- **Generated (UTC)**: `{timestamp}`\n")

    content.append("## 1. Git Status (`git status --short`)")
    content.append("```")
    content.append(git_status if git_status else "(clean)")
    content.append("```\n")

    content.append("## 2. Test Suite Counts")
    content.append(f"- **Root Test Suite**: `{'PASS' if root_code == 0 else 'FAIL'}` (`{root_test_out.splitlines()[-1] if root_test_out else 'N/A'}`)")
    content.append(f"- **RegenBench Test Suite**: `{'PASS' if bench_code == 0 else 'FAIL'}` (`{bench_test_out.splitlines()[-1] if bench_test_out else 'N/A'}`)\n")

    content.append("### Root Test Suite Output")
    content.append("```")
    content.append(root_test_out)
    content.append("```\n")

    content.append("### RegenBench Test Suite Output")
    content.append("```")
    content.append(bench_test_out)
    content.append("```\n")

    content.append("## 3. Step 2: Gold Labels Test (`tests/test_mode_m_gold.py`)")
    content.append(f"Exit code: `{gold_code}`")
    content.append("```")
    content.append(gold_out)
    content.append("```\n")

    content.append("## 4. Step 3: Silent Exceptions AST Scan (`tests/test_no_silent_except.py`)")
    content.append(f"Exit code: `{except_code}`")
    content.append("```")
    content.append(except_out)
    content.append("```\n")

    content.append("## 5. Step 4: Verification Checks (`scripts/verify_results.py`)")
    content.append(f"Exit code: `{verify_code}`")
    content.append("```")
    content.append(verify_out)
    content.append("```\n")

    content.append("## 6. Files in `experiments/summary` (Row Count and SHA-256)")
    content.append("| File | Rows | SHA-256 |")
    content.append("| --- | --- | --- |")
    for fname, count, sha in files_info:
        content.append(f"| `{fname}` | {count} | `{sha}` |")
    content.append("")

    report_text = "\n".join(content)
    report_file.write_text(report_text, encoding="utf-8")

    print(f"Generated report: {report_file}")


if __name__ == "__main__":
    main()
