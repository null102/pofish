"""Detect whether a file is a POSIX-family shell script."""

from __future__ import annotations

import re
from pathlib import Path

POSIX_SHEBANG = re.compile(r"^#!.*\b(sh|bash|dash|ksh|zsh)\b")
POSIX_EXTENSIONS = {".sh", ".bash", ".ksh", ".dash"}


def is_posix_script(path: Path) -> bool:
    """Return True if *path* looks like a POSIX-family shell script.

    Detection rules:
      * Extension matches a known shell extension, OR
      * First line is a shebang referencing a POSIX-family shell.
    """
    if path.suffix in POSIX_EXTENSIONS:
        return True
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            first = f.readline()
    except OSError:
        return False
    return bool(POSIX_SHEBANG.match(first))
