"""Scan a codebase root and return source files worth indexing.

Provides a small, dependency-light recursive scanner that:
- walks a root directory
- applies an allowlist of source-code file extensions
- skips common ignored directories and gitignored paths
- enforces a max file size and basic binary-file sniff
- returns deterministic, root-relative POSIX paths
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from pathlib import Path

from gitignore_parser import parse_gitignore

DEFAULT_ALLOWED_EXTENSIONS: frozenset[str] = frozenset({
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".go",
    ".h",
    ".hpp",
    ".java",
    ".js",
    ".jsx",
    ".php",
    ".ps1",
    ".py",
    ".rb",
    ".rs",
    ".sh",
    ".ts",
    ".tsx",
})

DEFAULT_IGNORED_DIRS: frozenset[str] = frozenset({
    ".git",
    ".hg",
    ".svn",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "out",
    "target",
    "coverage",
})

DEFAULT_MAX_FILE_SIZE_BYTES: int = 1_000_000


def scan_codebase(
    root_path: str | Path,
    *,
    allowed_extensions: Iterable[str] | None = None,
    ignored_dirs: Iterable[str] | None = None,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
    respect_gitignore: bool = True,
) -> list[str]:
    """Recursively scan a codebase root and return indexable source file paths.

    Args:
        root_path: Root directory to scan.
        allowed_extensions: File extensions to include (e.g. ".py"). Compared case-insensitively.
            Defaults to a source-code-focused allowlist.
        ignored_dirs: Directory names to skip anywhere in the tree.
        max_file_size_bytes: Maximum file size in bytes; larger files are skipped.
        respect_gitignore: Whether to apply the root .gitignore (if present).

    Returns:
        Sorted list of discovered file paths relative to ``root_path`` using POSIX separators.

    Raises:
        FileNotFoundError: If ``root_path`` does not exist.
        NotADirectoryError: If ``root_path`` is not a directory.
        ValueError: If ``max_file_size_bytes`` is negative.
    """
    root = Path(root_path)
    if not root.exists():
        raise FileNotFoundError(f"Root path does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Root path is not a directory: {root}")
    if max_file_size_bytes < 0:
        raise ValueError("max_file_size_bytes must be >= 0")
    root = root.resolve()

    source_extensions = (
        DEFAULT_ALLOWED_EXTENSIONS if allowed_extensions is None else allowed_extensions
    )
    extensions: set[str] = set()
    for ext in source_extensions:
        value = ext.strip().lower()
        if value:
            extensions.add(value if value.startswith(".") else f".{value}")

    ignored_names = (
        DEFAULT_IGNORED_DIRS
        if ignored_dirs is None
        else {name.strip() for name in ignored_dirs if name.strip()}
    )
    ignored = _ignore_matcher(root, respect_gitignore)

    discovered: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        current_dir = Path(dirpath)
        # Prune in-place so os.walk never descends into ignored directories.
        dirnames[:] = [
            name
            for name in dirnames
            if name not in ignored_names and not ignored(current_dir / name)
        ]

        for filename in filenames:
            path = current_dir / filename
            if _is_indexable(path, extensions, max_file_size_bytes, ignored):
                discovered.append(path.relative_to(root).as_posix())

    return sorted(discovered)


def _ignore_matcher(root: Path, respect_gitignore: bool) -> Callable[[Path], bool]:
    """Build a predicate that reports whether a path is gitignored.

    Args:
        root: Resolved scan root that owns the .gitignore file.
        respect_gitignore: Whether to load the root .gitignore at all.

    Returns:
        Total predicate over file and directory paths; always False when
        gitignore handling is disabled or no root .gitignore exists.
    """
    gitignore_path = root / ".gitignore"
    if not respect_gitignore or not gitignore_path.is_file():
        return lambda _: False

    raw_matcher = parse_gitignore(gitignore_path)
    # gitignore_parser only preserves the trailing separator for directory
    # negation rules when the input string ends with a forward slash, so every
    # directory check must use one.
    return lambda path: raw_matcher(
        f"{path.as_posix()}/" if path.is_dir() else path.as_posix()
    )


def _is_indexable(
    path: Path,
    allowed_extensions: set[str],
    max_file_size_bytes: int,
    ignored: Callable[[Path], bool],
) -> bool:
    """Check whether a candidate file should be included in the scan.

    Args:
        path: Candidate file path.
        allowed_extensions: Normalized extension allowlist.
        max_file_size_bytes: Maximum allowed file size in bytes.
        ignored: Predicate reporting gitignored paths.

    Returns:
        True if the path is a regular, allowed, in-size, non-binary file.
    """
    if (
        path.is_symlink()
        or not path.is_file()
        or path.suffix.lower() not in allowed_extensions
    ):
        return False
    if ignored(path):
        return False

    try:
        if path.stat().st_size > max_file_size_bytes:
            return False
        with path.open("rb") as handle:
            return b"\x00" not in handle.read(8192)
    except OSError:
        # Files that vanish or cannot be read during a scan are skipped.
        return False
