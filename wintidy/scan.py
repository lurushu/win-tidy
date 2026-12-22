"""Yeniden üretilebilen klasörlerin ve geçici dosyaların boyutunu ölçer. Hiçbir şey silmez."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

# Sembolik bağ ve junction izlenmez (döngü ve aynı dosyayı iki kez sayma olmasın).
# OneDrive klasörleri de "reparse point" olduğundan yalnızca bu iki etiket atlanır.
_LINK_TAGS = {0xA000000C, 0xA0000003}


@dataclass(frozen=True)
class Item:
    category: str
    path: Path
    size: int


def _is_link(entry: os.DirEntry) -> bool:
    if entry.is_symlink():
        return True
    info = entry.stat(follow_symlinks=False)
    return getattr(info, "st_reparse_tag", 0) in _LINK_TAGS


def _entries(path: Path):
    try:
        with os.scandir(path) as iterator:
            yield from iterator
    except OSError:  # erişim izni yok ya da klasör kayboldu
        return


def folder_size(path: Path) -> int:
    total = 0
    pending = [path]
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
            else:
                total += info.st_size
    return total


def dev_category(path: Path) -> str | None:
    """Klasör yeniden üretilebilen bir geliştirme klasörü mü? İşaret dosyası aranır."""
    name = path.name
    if name == "node_modules" and (path.parent / "package.json").is_file():
        return "node_modules"
    if name in (".venv", "venv") and (path / "pyvenv.cfg").is_file():
        return "Python sanal ortamı"
    if name == "target" and ((path.parent / "pom.xml").is_file() or (path.parent / "Cargo.toml").is_file()):
        return "Maven/Cargo derleme çıktısı"
    if name == "__pycache__":
        return "Python önbelleği"
    if name == "dists" and path.parent.name == "wrapper" and path.parent.parent.name == ".maven":
        return "Maven wrapper dağıtımı"
    return None


def find_dev_folders(root: Path) -> list[Item]:
    found: list[Item] = []
    pending = [root]
    while pending:
        for entry in _entries(pending.pop()):
            try:
                if not entry.is_dir(follow_symlinks=False) or _is_link(entry):
                    continue
            except OSError:
                continue
            path = Path(entry.path)
            category = dev_category(path)
            if category:
                found.append(Item(category, path, folder_size(path)))  # içine ayrıca girilmez
            elif entry.name != ".git":
                pending.append(path)
    return found


def cache_folders(env: dict[str, str] | None = None) -> list[tuple[str, Path]]:
    env = os.environ if env is None else env
    local = env.get("LOCALAPPDATA")
    candidates: list[tuple[str, Path]] = []
    if env.get("TEMP"):
        candidates.append(("Geçici dosyalar", Path(env["TEMP"])))
    if local:
        candidates += [("pip önbelleği", Path(local) / "pip" / "Cache"),
                       ("npm önbelleği", Path(local) / "npm-cache")]
    if env.get("SystemRoot"):
        candidates.append(("Windows geçici dosyaları", Path(env["SystemRoot"]) / "Temp"))
    return candidates


def scan(roots: list[Path], env: dict[str, str] | None = None) -> list[Item]:
    """Önbellekler ile verilen köklerdeki geliştirme klasörleri, büyükten küçüğe."""
    items = [Item(category, path, folder_size(path)) for category, path in cache_folders(env) if path.is_dir()]
    for root in roots:
        items += find_dev_folders(root)
    return sorted((i for i in items if i.size), key=lambda i: i.size, reverse=True)
