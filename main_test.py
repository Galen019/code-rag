"""Tests for the CLI entry point (main.py).

Covers:
- JSON output for a scanned directory
- error handling for invalid roots
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import main


def _write(path: Path, content: str = "x") -> None:
    """Create a file (and parents) with given text content.

    Args:
        path: Destination file path.
        content: Text content to write.

    Returns:
        None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_main_prints_json_file_list(capsys, tmp_path: Path) -> None:
    _write(tmp_path / "src/app.ts", "export {}\n")
    _write(tmp_path / "package.json", "{}")

    code = main.main([str(tmp_path)])

    captured = capsys.readouterr()
    assert code == 0
    assert json.loads(captured.out) == ["src/app.ts"]


def test_main_returns_error_for_missing_root(capsys, tmp_path: Path) -> None:
    missing = tmp_path / "missing"

    # Scan errors are reported through parser.exit, which raises SystemExit.
    with pytest.raises(SystemExit) as exc:
        main.main([str(missing)])

    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert "Root path does not exist" in captured.err
