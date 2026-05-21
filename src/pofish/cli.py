"""Command-line interface for pofish."""

from __future__ import annotations

import argparse
import fnmatch
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

from . import __version__
from .converter import convert_text
from .detector import is_posix_script

DEFAULT_EXCLUDES = (
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
)


def _iter_candidates(
    root: Path,
    recursive: bool,
    excludes: tuple[str, ...],
) -> Iterable[Path]:
    """Yield candidate files under *root*, honouring exclude patterns."""

    def _excluded(p: Path) -> bool:
        rel = p.relative_to(root) if p != root else Path(".")
        parts = rel.parts
        for pat in excludes:
            if any(fnmatch.fnmatch(part, pat) for part in parts):
                return True
            if fnmatch.fnmatch(str(rel), pat):
                return True
        return False

    if recursive:
        for dirpath, dirnames, filenames in os.walk(root):
            dpath = Path(dirpath)
            # Prune excluded dirs in-place so os.walk skips them
            dirnames[:] = [d for d in dirnames if not _excluded(dpath / d)]
            for fn in filenames:
                fp = dpath / fn
                if not _excluded(fp):
                    yield fp
    else:
        for fp in sorted(root.iterdir()):
            if fp.is_file() and not _excluded(fp):
                yield fp


def _validate_with_fish(path: Path) -> tuple[bool, str]:
    """Run `fish -n` against *path* if fish is available."""
    fish = shutil.which("fish")
    if fish is None:
        return True, ""
    try:
        result = subprocess.run(
            [fish, "-n", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as e:
        return False, str(e)
    if result.returncode == 0:
        return True, ""
    return False, (result.stderr or result.stdout).strip()


def _output_path(src: Path, inplace: bool) -> Path:
    if inplace:
        return src
    if src.suffix in {".sh", ".bash", ".ksh", ".dash"}:
        return src.with_suffix(".fish")
    # Files matched by shebang only: append .fish
    return src.with_name(src.name + ".fish")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pofish",
        description="Convert POSIX shell scripts in a directory to fish syntax.",
    )
    p.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Directory to scan (default: current directory).",
    )
    p.add_argument(
        "-i", "--inplace",
        action="store_true",
        help="Overwrite source files. A .orig backup is kept next to each file.",
    )
    p.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="Show what would be converted, write nothing.",
    )
    p.add_argument(
        "-R", "--no-recursive",
        dest="recursive",
        action="store_false",
        help="Only scan the top-level of PATH (default: recursive).",
    )
    p.add_argument(
        "-e", "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="Glob pattern to exclude (may be given multiple times). "
             "Defaults already cover .git, node_modules, venv, etc.",
    )
    p.add_argument(
        "-v", "--validate",
        action="store_true",
        help="Run `fish -n` on each output file (requires fish on PATH).",
    )
    p.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress per-file output.",
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"pofish: {root} is not a directory", file=sys.stderr)
        return 2

    excludes = tuple(DEFAULT_EXCLUDES) + tuple(args.exclude)

    converted = 0
    skipped = 0
    failed = 0

    for path in _iter_candidates(root, args.recursive, excludes):
        if path.suffix == ".fish":
            continue
        if not is_posix_script(path):
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError as e:
            print(f"pofish: skip {path}: {e}", file=sys.stderr)
            skipped += 1
            continue

        new_text = convert_text(text)
        out_path = _output_path(path, args.inplace)

        if args.dry_run:
            if not args.quiet:
                print(f"[dry] {path} -> {out_path}")
            converted += 1
            continue

        try:
            if args.inplace:
                backup = path.with_name(path.name + ".orig")
                if not backup.exists():
                    shutil.copy2(path, backup)
            out_path.write_text(new_text, encoding="utf-8")
            # Preserve exec bit
            mode = path.stat().st_mode
            if mode & 0o111:
                os.chmod(out_path, mode)
        except OSError as e:
            print(f"pofish: write failed {out_path}: {e}", file=sys.stderr)
            failed += 1
            continue

        msg = f"[ok]  {path} -> {out_path}"

        if args.validate:
            ok, err = _validate_with_fish(out_path)
            if not ok:
                msg = f"[bad] {path} -> {out_path}  ({err})"
                failed += 1
            else:
                converted += 1
        else:
            converted += 1

        if not args.quiet:
            print(msg)

    if not args.quiet:
        print(
            f"\nDone. converted={converted} skipped={skipped} failed={failed}",
            file=sys.stderr,
        )

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
