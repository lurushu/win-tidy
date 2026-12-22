"""Temizlik yalnızca geçici test klasörlerinde denenir."""

import io
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from wintidy import __main__ as cli
from wintidy.clean import execute, is_safe_root, make_plan

LATER = time.time() + 30 * 86400  # dosyalar "30 gün eski" sayılsın


def write(path: Path, size: int = 3) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


def test_recent_files_are_not_planned(tmp_path):
    write(tmp_path / "new")
    assert make_plan("t", tmp_path, min_age_days=7).files == []
    assert len(make_plan("t", tmp_path, min_age_days=7, now=LATER).files) == 1


def test_execute_deletes_planned_files_logs_them_and_keeps_root(tmp_path):
    root = tmp_path / "cache"
    old = write(root / "a" / "b" / "old", 10)
    plan = make_plan("t", root)
    added_after_plan = write(root / "a" / "later")
    log = io.StringIO()
    assert execute(plan, log) == (1, 10, 0)
    assert not old.exists() and added_after_plan.exists() and root.is_dir()
    assert not (root / "a" / "b").exists()
    assert log.getvalue().strip() == str(old)


def test_file_touched_after_plan_is_skipped(tmp_path):
    root = tmp_path / "temp"
    path = write(root / "f")
    plan = make_plan("t", root, min_age_days=7, now=LATER)
    os.utime(path, (LATER, LATER))
    assert execute(plan, io.StringIO(), now=LATER) == (0, 0, 1)
    assert path.exists()


def test_links_are_not_followed(tmp_path):
    outside = write(tmp_path / "outside" / "keep")
    root = tmp_path / "cache"
    root.mkdir()
    if sys.platform == "win32":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "link"), str(outside.parent)],
                       check=True, capture_output=True)
    else:
        (root / "link").symlink_to(outside.parent, target_is_directory=True)
    assert make_plan("t", root).files == []
    assert outside.exists()


def test_dangerous_roots_are_rejected(tmp_path):
    assert not is_safe_root(Path(tmp_path.anchor))
    assert not is_safe_root(tmp_path, home=tmp_path)
    assert not is_safe_root(tmp_path, home=tmp_path / "user")
    assert not is_safe_root(Path("relative"))


@pytest.mark.parametrize("answer", ["", "e", "yes", "hayır"])
def test_anything_but_evet_keeps_files(tmp_path, answer):
    path = write(tmp_path / "cache" / "f")
    cli.run_clean(False, [("t", path.parent, 0)], ask=lambda _: answer, interactive=True)
    assert path.exists()


def test_evet_deletes_and_writes_log(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "appdata"))
    path = write(tmp_path / "cache" / "f")
    cli.run_clean(False, [("t", path.parent, 0)], ask=lambda _: "evet", interactive=True)
    assert not path.exists()
    assert list((tmp_path / "appdata" / "win-tidy").glob("clean-*.log"))


@pytest.mark.parametrize("dry_run,interactive", [(True, True), (False, False)])
def test_dry_run_or_non_interactive_never_asks_or_deletes(tmp_path, dry_run, interactive):
    path = write(tmp_path / "cache" / "f")

    def fail(_):
        raise AssertionError("onay sorulmamalı")

    cli.run_clean(dry_run, [("t", path.parent, 0)], ask=fail, interactive=interactive)
    assert path.exists()
