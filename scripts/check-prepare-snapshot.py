#!/usr/bin/env python3
"""Check that preparing a report preserves its snapshot evidence."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def prepare(cli: str, snapshot: Path, output_dir: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            cli,
            "prepare",
            "--title", "Local report",
            "--description", "Test fixture",
            "--snapshot", str(snapshot),
            "--output-dir", str(output_dir),
        ],
        capture_output=True,
        text=True,
    )


def main() -> int:
    cli = sys.argv[1]
    with TemporaryDirectory(prefix="xcfb-prepare-") as temporary_dir:
        root = Path(temporary_dir)
        json_report = root / "feedback-submission.json"
        markdown_report = root / "feedback-submission.md"
        reports = {
            json_report: b"existing JSON report\n",
            markdown_report: b"existing Markdown report\n",
        }
        for path, content in reports.items():
            path.write_bytes(content)

        hard_link = root / "evidence.json"
        os.link(json_report, hard_link)
        for snapshot in (json_report, markdown_report, hard_link):
            result = prepare(cli, snapshot, root)
            if result.returncode != 1 or "same file" not in result.stderr:
                sys.exit(f"Expected a snapshot collision for {snapshot.name}: {result}")
            if any(path.read_bytes() != content for path, content in reports.items()):
                sys.exit(f"Preparing with {snapshot.name} changed an existing report")

        output_dir = root / "new-report"
        result = prepare(cli, markdown_report, output_dir)
        result.check_returncode()
        if any(not (output_dir / path.name).is_file() for path in reports):
            sys.exit("Expected both report files in the separate output directory")
        if markdown_report.read_bytes() != reports[markdown_report]:
            sys.exit("Preparing in a separate directory changed the snapshot")

    print("Prepare preserves snapshot evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
