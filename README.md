# pofish

> Batch-convert POSIX shell scripts in a directory to [fish](https://fishshell.com/) syntax.

`pofish` walks a directory, finds every POSIX-family shell script (`sh`, `bash`, `dash`, `ksh`, `zsh`), and rewrites the common syntactic constructs into fish. It is a **best-effort** transformer — perfect translation between POSIX shell and fish is not possible, so the focus is on covering the cases that account for the vast majority of small scripts, and leaving anything ambiguous untouched.

## Install

```sh
pip install pofish
```

Or from source:

```sh
git clone https://github.com/null102/pofish
cd pofish
pip install -e .
```

Requires Python 3.9+. `fish` itself is **not** required to run pofish — only if you want the `--validate` flag.

## Quick start

```sh
# Convert every shell script in the current directory (recursively)
# Each foo.sh becomes a sibling foo.fish; the original is kept.
pofish

# Preview without writing
pofish --dry-run

# Overwrite source files in place (creates .orig backups)
pofish --inplace

# Validate every output with `fish -n` after writing
pofish --validate

# Scan a specific directory, skip a folder, no recursion
pofish ./scripts --no-recursive --exclude vendor
```

## CLI

```
pofish [PATH] [options]

positional:
  PATH                 directory to scan (default: .)

options:
  -i, --inplace        overwrite source files (keeps .orig backup)
  -n, --dry-run        show what would be converted, write nothing
  -R, --no-recursive   only scan the top-level of PATH
  -e, --exclude PAT    glob to exclude (repeatable). Defaults already cover
                       .git, node_modules, venv, dist, build, __pycache__, ...
  -v, --validate       run `fish -n` on each output (requires fish on PATH)
  -q, --quiet          suppress per-file output
      --version        print version and exit
```

Exit codes: `0` success, `1` one or more files failed validation/write, `2` bad usage.

## What gets converted

| POSIX                                | fish                          |
|--------------------------------------|-------------------------------|
| `#!/bin/bash` / `#!/usr/bin/env sh`  | `#!/usr/bin/env fish`         |
| `FOO=bar`                            | `set FOO bar`                 |
| `export FOO=bar`                     | `set -x FOO bar`              |
| `local x=1`                          | `set -l x 1`                  |
| `` `cmd` `` / `$(cmd)`               | `(cmd)`                       |
| `[ -f x ]`                           | `test -f x`                   |
| `if … ; then` / `while … ; do`       | `if …` / `while …`            |
| `fi` / `done` / `esac`               | `end`                         |
| `elif`                               | `else if`                     |
| `foo() { … }` / `function foo() { … }` | `function foo … end`        |
| `a && b \|\| c`                      | `a; and b; or c`              |

## What is NOT converted

These constructs are left as-is. Expect to fix them by hand:

- Heredocs (`<<EOF … EOF`)
- Arrays and `${arr[@]}` expansion
- Parameter expansion modifiers: `${var:-x}`, `${var%pat}`, `${var//a/b}`, …
- `trap`, `set -e`, `set -o pipefail`
- `case … esac` branches (only the closing `esac` is rewritten)
- Process substitution `<(…)` / `>(…)`
- Multi-line command continuations (`\` at end of line)

The conversion is purely line-by-line and regex-based, deliberately conservative. If you have a script doing something subtle, **read the diff before trusting it.**

## Library use

```python
from pofish import convert_text, is_posix_script
from pathlib import Path

p = Path("install.sh")
if is_posix_script(p):
    Path("install.fish").write_text(convert_text(p.read_text()))
```

## Development

```sh
git clone https://github.com/null102/pofish
cd pofish
python -m venv .venv && source .venv/bin/activate.fish  # or activate
pip install -e ".[dev]"
pytest
```

Project layout:

```
pofish/
├── src/pofish/
│   ├── __init__.py     public API
│   ├── __main__.py     `python -m pofish` entry
│   ├── cli.py          argparse CLI
│   ├── converter.py    line/text conversion
│   └── detector.py     POSIX-script detection
├── tests/
└── pyproject.toml
```

## License

MIT. See [LICENSE](LICENSE).
