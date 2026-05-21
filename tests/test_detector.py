from pathlib import Path

import pytest

from pofish.detector import is_posix_script


def test_extension_sh(tmp_path: Path):
    f = tmp_path / "x.sh"
    f.write_text("echo hi\n")
    assert is_posix_script(f)


def test_extension_bash(tmp_path: Path):
    f = tmp_path / "x.bash"
    f.write_text("echo hi\n")
    assert is_posix_script(f)


def test_shebang_bash(tmp_path: Path):
    f = tmp_path / "runme"
    f.write_text("#!/usr/bin/env bash\necho hi\n")
    assert is_posix_script(f)


def test_shebang_sh(tmp_path: Path):
    f = tmp_path / "runme"
    f.write_text("#!/bin/sh\necho hi\n")
    assert is_posix_script(f)


def test_non_shell(tmp_path: Path):
    f = tmp_path / "x.py"
    f.write_text("print('hi')\n")
    assert not is_posix_script(f)


def test_no_shebang_no_ext(tmp_path: Path):
    f = tmp_path / "readme"
    f.write_text("hello\n")
    assert not is_posix_script(f)
