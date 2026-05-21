"""POSIX shell -> fish shell line-level conversion.

This is a best-effort syntactic transformer. It handles the common cases
that account for the majority of small scripts, but is intentionally
conservative: anything ambiguous is left as-is rather than guessed at.

Known unsupported constructs (left untouched, may need manual review):
  * Heredocs (<<EOF ... EOF)
  * Arrays and ${var[@]} style expansion
  * Parameter expansion modifiers (${var:-x}, ${var%pat}, ...)
  * trap / set -e / set -o pipefail
  * case ... esac branches (only `esac` -> `end` is handled)
  * Process substitution <(...) and >(...)
"""

from __future__ import annotations

import re

_SHEBANG_RE = re.compile(r"^#!.*\b(sh|bash|dash|ksh|zsh)\b")
_BACKTICK_RE = re.compile(r"`([^`]*)`")
_DOLLAR_PAREN_RE = re.compile(r"\$\(([^()]*)\)")
_EXPORT_RE = re.compile(r"^(\s*)export\s+([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
_LOCAL_RE = re.compile(r"^(\s*)local\s+([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
_ASSIGN_RE = re.compile(r"^(\s*)([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
_TEST_RE = re.compile(r"\[\s+(.*?)\s+\]")
_THEN_RE = re.compile(r";\s*then\b")
_DO_RE = re.compile(r";\s*do\b")
_FI_RE = re.compile(r"^(\s*)fi\b")
_DONE_RE = re.compile(r"^(\s*)done\b")
_ESAC_RE = re.compile(r"^(\s*)esac\b")
_ELIF_RE = re.compile(r"^(\s*)elif\b")
_FUNC_KW_RE = re.compile(r"^(\s*)function\s+([A-Za-z_][\w-]*)\s*\(\s*\)\s*\{")
_FUNC_RE = re.compile(r"^(\s*)([A-Za-z_][\w-]*)\s*\(\s*\)\s*\{")
_CLOSE_BRACE_RE = re.compile(r"^(\s*)\}[ \t]*$", re.MULTILINE)
_AND_RE = re.compile(r"\s*&&\s*")
_OR_RE = re.compile(r"\s*\|\|\s*")


def convert_line(line: str) -> str:
    """Convert a single line of POSIX shell to fish.

    Lines that are pure comments are returned unchanged, except for the
    shebang line which is rewritten to fish.
    """
    if line.startswith("#!") and _SHEBANG_RE.match(line):
        return "#!/usr/bin/env fish\n" if line.endswith("\n") else "#!/usr/bin/env fish"

    if line.lstrip().startswith("#"):
        return line

    s = line

    # Command substitution
    s = _BACKTICK_RE.sub(r"(\1)", s)
    s = _DOLLAR_PAREN_RE.sub(r"(\1)", s)

    # Variable assignment forms (order matters: export/local before bare)
    s = _EXPORT_RE.sub(r"\1set -x \2 \3", s)
    s = _LOCAL_RE.sub(r"\1set -l \2 \3", s)
    s = _ASSIGN_RE.sub(r"\1set \2 \3", s)

    # Test brackets
    s = _TEST_RE.sub(r"test \1", s)

    # Control flow connectors
    s = _THEN_RE.sub("", s)
    s = _DO_RE.sub("", s)

    # Block terminators -> end
    s = _FI_RE.sub(r"\1end", s)
    s = _DONE_RE.sub(r"\1end", s)
    s = _ESAC_RE.sub(r"\1end", s)
    s = _ELIF_RE.sub(r"\1else if", s)

    # Function definitions
    s = _FUNC_KW_RE.sub(r"\1function \2", s)
    s = _FUNC_RE.sub(r"\1function \2", s)
    s = _CLOSE_BRACE_RE.sub(r"\1end", s)

    # Logical connectors
    s = _AND_RE.sub("; and ", s)
    s = _OR_RE.sub("; or ", s)

    return s


def convert_text(text: str) -> str:
    """Convert a full POSIX shell script to fish."""
    return "".join(convert_line(line) for line in text.splitlines(keepends=True))
