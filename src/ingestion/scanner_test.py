"""Tests for the codebase file scanner.

Covers:
- basic recursive discovery and root-relative POSIX output
- default allowlist/ignored-dir behavior and deterministic ordering
- root .gitignore handling, including directory negation rules
- max-size filtering, binary sniffing, and invalid root/input validation
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.ingestion.scanner import scan_codebase


def _write(path: Path, content: str | bytes = "x") -> None:
    """Create a file (and parents) with given content.

    Args:
        path: Destination file path.
        content: Text or bytes to write.

    Returns:
        None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")


def test_scan_codebase_returns_relative_source_files_and_ignores_common_noise(tmp_path: Path) -> None:
    _write(tmp_path / "src/app.module.ts", "export class AppModule {}\n")
    _write(tmp_path / "src/auth/auth.controller.ts", "export class AuthController {}\n")
    _write(tmp_path / "src/auth/auth.service.ts", "export class AuthService {}\n")
    _write(tmp_path / "src/users/users.service.ts", "export class UsersService {}\n")
    _write(tmp_path / "test/app.e2e-spec.ts", "describe('app', () => {});\n")
    # non-allowlisted / noise
    _write(tmp_path / "package.json", '{"name":"demo"}')
    _write(tmp_path / "README.md", "# readme")
    _write(tmp_path / "node_modules/pkg/index.ts", "export const x = 1;")
    _write(tmp_path / ".git/hooks/pre-commit", "#!/bin/sh")
    _write(tmp_path / "dist/app.js", "console.log('built')")
    _write(tmp_path / "venv/lib/site.py", "x=1")

    result = scan_codebase(tmp_path)

    assert result == [
        "src/app.module.ts",
        "src/auth/auth.controller.ts",
        "src/auth/auth.service.ts",
        "src/users/users.service.ts",
        "test/app.e2e-spec.ts",
    ]


def test_scan_codebase_respects_root_gitignore(tmp_path: Path) -> None:
    _write(tmp_path / ".gitignore", "ignored/\nsecret.ts\n*.generated.ts\n")
    _write(tmp_path / "src/keep.ts", "export const keep = true;\n")
    _write(tmp_path / "src/secret.ts", "export const secret = true;\n")
    _write(tmp_path / "src/file.generated.ts", "export const gen = true;\n")
    _write(tmp_path / "ignored/inside.ts", "export const nope = true;\n")

    result = scan_codebase(tmp_path)

    assert result == ["src/keep.ts"]


def test_scan_codebase_respects_negated_gitignore_directory(tmp_path: Path) -> None:
    _write(tmp_path / ".gitignore", "logs\n!logs/\n")
    _write(tmp_path / "logs/keep.py", "print('ok')\n")

    assert scan_codebase(tmp_path) == ["logs/keep.py"]


def test_scan_codebase_can_disable_gitignore(tmp_path: Path) -> None:
    _write(tmp_path / ".gitignore", "secret.ts\n")
    _write(tmp_path / "secret.ts", "export const secret = true;\n")

    result = scan_codebase(tmp_path, respect_gitignore=False)

    assert result == ["secret.ts"]


def test_scan_codebase_skips_large_and_binary_files(tmp_path: Path) -> None:
    _write(tmp_path / "small.py", "print('ok')\n")
    _write(tmp_path / "big.py", "a" * 50)
    _write(tmp_path / "binary.py", b"print('hi')\x00\x01\x02")

    result = scan_codebase(tmp_path, max_file_size_bytes=20)

    assert result == ["small.py"]


def test_scan_codebase_allows_custom_extensions_and_ignored_dirs(tmp_path: Path) -> None:
    _write(tmp_path / "src/app.ts", "export {}")
    _write(tmp_path / "notes.md", "hello")
    _write(tmp_path / "customskip/hidden.py", "print('x')")

    result = scan_codebase(
        tmp_path,
        allowed_extensions=["md", ".TS"],  # mixed forms
        ignored_dirs=["customskip"],
    )

    assert result == ["notes.md", "src/app.ts"]


def test_scan_codebase_returns_deterministic_sorted_unique_paths(tmp_path: Path) -> None:
    _write(tmp_path / "b.py", "b=1")
    _write(tmp_path / "a.py", "a=1")
    _write(tmp_path / "nested/c.py", "c=1")

    first = scan_codebase(tmp_path)
    second = scan_codebase(tmp_path)

    assert first == ["a.py", "b.py", "nested/c.py"]
    assert first == second


def test_scan_codebase_raises_for_missing_or_non_directory_root(tmp_path: Path) -> None:
    missing = tmp_path / "nope"
    file_path = tmp_path / "file.txt"
    _write(file_path, "hi")

    with pytest.raises(FileNotFoundError):
        scan_codebase(missing)
    with pytest.raises(NotADirectoryError):
        scan_codebase(file_path)


def test_scan_codebase_rejects_negative_max_size(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        scan_codebase(tmp_path, max_file_size_bytes=-1)
