"""Güvenli temizlik: önce plan çıkarılır, silme yalnızca plandaki dosyalar için ve onaydan sonra yapılır."""

from __future__ import annotations

import os
import stat
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

from wintidy.scan import _entries, _is_link

TEMP_MIN_AGE_DAYS = 7


@dataclass
class Plan:
    category: str
    root: Path
    min_age_days: int
    files: list[tuple[Path, int]] = field(default_factory=list)

    @property
    def size(self) -> int:
        return sum(size for _, size in self.files)

    def largest_folders(self, count: int = 5) -> list[tuple[str, int]]:
        """Kullanıcı neyin silineceğini görsün diye kökün altındaki en büyük öğeler."""
        totals: dict[str, int] = {}
        for path, size in self.files:
            top = path.relative_to(self.root).parts[0]
            totals[top] = totals.get(top, 0) + size
        return sorted(totals.items(), key=lambda item: item[1], reverse=True)[:count]


def is_safe_root(root: Path, home: Path | None = None) -> bool:
    """Yanlış bir ortam değişkeni yüzünden sürücü kökü ya da kullanıcı klasörü temizlenmesin."""
    home = (home or Path.home()).resolve()
    if not root.is_absolute() or not root.is_dir() or root.is_symlink():
        return False
    resolved = root.resolve()
    return resolved != Path(resolved.anchor) and resolved != home and resolved not in home.parents


def _old_enough(info: os.stat_result, min_age_days: int, now: float) -> bool:
    # Yeni kopyalanan dosyanın değiştirilme tarihi eski olabilir; oluşturulma tarihine de bakılır
    # Python 3.12'den önce Windows'ta oluşturulma tarihi st_ctime alanındadır
    created = getattr(info, "st_birthtime", info.st_ctime if sys.platform == "win32" else 0)
    newest = max(info.st_mtime, created)
    return now - newest >= min_age_days * 86400


def make_plan(category: str, root: Path, min_age_days: int = 0, now: float | None = None) -> Plan:
    plan = Plan(category, root, min_age_days)
    if not is_safe_root(root):
        return plan
    now = time.time() if now is None else now
    pending = [root]
    while pending:
        for entry in _entries(pending.pop()):
            try:
                if _is_link(entry):
                    continue
                info = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            if stat.S_ISDIR(info.st_mode):
                pending.append(Path(entry.path))
            elif stat.S_ISREG(info.st_mode) and _old_enough(info, min_age_days, now):
                plan.files.append((Path(entry.path), info.st_size))
    return plan


def default_targets(env: dict[str, str] | None = None) -> list[tuple[str, Path, int]]:
    """Silinmesine izin verilen yerler. Proje klasörleri bilerek bu listede yok."""
    env = os.environ if env is None else env
    targets: list[tuple[str, Path, int]] = []
    if env.get("LOCALAPPDATA"):
        local = Path(env["LOCALAPPDATA"])
        targets += [("pip önbelleği", local / "pip" / "Cache", 0),
                    ("npm önbelleği", local / "npm-cache" / "_cacache", 0)]
    if env.get("TEMP"):
        targets.append((f"{TEMP_MIN_AGE_DAYS} günden eski geçici dosyalar", Path(env["TEMP"]), TEMP_MIN_AGE_DAYS))
    return targets


def execute(plan: Plan, log: TextIO, now: float | None = None) -> tuple[int, int, int]:
    """Plandaki dosyaları kalıcı olarak siler; (silinen, boşalan bayt, atlanan) döndürür."""
    now = time.time() if now is None else now
    deleted = freed = skipped = 0
    parents: set[Path] = set()
    for path, size in plan.files:
        try:
            info = os.lstat(path)
            # Onay beklenirken değişmiş, bağa dönüşmüş ya da yeniden kullanılmış olabilir
            if not stat.S_ISREG(info.st_mode) or not _old_enough(info, plan.min_age_days, now):
                skipped += 1
                continue
            os.remove(path)
        except OSError:  # kullanımda ya da izin yok
            skipped += 1
            continue
        deleted += 1
        freed += size
        parents.add(path.parent)
        log.write(f"{path}\n")

    for folder in sorted(parents, key=lambda p: len(p.parts), reverse=True):
        while folder != plan.root and plan.root in folder.parents:
            try:
                folder.rmdir()  # yalnızca boşsa silinir
            except OSError:
                break
            folder = folder.parent
    return deleted, freed, skipped
