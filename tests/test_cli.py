from pathlib import Path

from pofish.cli import main


def test_cli_creates_fish_alongside(tmp_path: Path, capsys):
    (tmp_path / "a.sh").write_text("export FOO=bar\nif [ -n \"$FOO\" ]; then\necho hi\nfi\n")
    rc = main([str(tmp_path), "--quiet"])
    assert rc == 0
    out = (tmp_path / "a.fish").read_text()
    assert "set -x FOO bar" in out
    assert "if test -n" in out
    # original is preserved
    assert (tmp_path / "a.sh").exists()


def test_cli_inplace_keeps_backup(tmp_path: Path):
    f = tmp_path / "a.sh"
    f.write_text("export X=1\n")
    rc = main([str(tmp_path), "--inplace", "--quiet"])
    assert rc == 0
    assert (tmp_path / "a.sh.orig").read_text() == "export X=1\n"
    assert "set -x X 1" in f.read_text()


def test_cli_dry_run(tmp_path: Path):
    f = tmp_path / "a.sh"
    f.write_text("export X=1\n")
    rc = main([str(tmp_path), "--dry-run", "--quiet"])
    assert rc == 0
    assert not (tmp_path / "a.fish").exists()
    assert f.read_text() == "export X=1\n"


def test_cli_exclude(tmp_path: Path):
    (tmp_path / "keep.sh").write_text("export A=1\n")
    skipdir = tmp_path / "skipme"
    skipdir.mkdir()
    (skipdir / "x.sh").write_text("export B=2\n")
    rc = main([str(tmp_path), "--exclude", "skipme", "--quiet"])
    assert rc == 0
    assert (tmp_path / "keep.fish").exists()
    assert not (skipdir / "x.fish").exists()


def test_cli_non_recursive(tmp_path: Path):
    (tmp_path / "top.sh").write_text("export A=1\n")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "deep.sh").write_text("export B=2\n")
    rc = main([str(tmp_path), "--no-recursive", "--quiet"])
    assert rc == 0
    assert (tmp_path / "top.fish").exists()
    assert not (sub / "deep.fish").exists()
