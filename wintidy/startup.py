"""Oturum açılışında başlayan programları listeler (Run anahtarları, Başlangıç klasörü). Salt okunur."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


@dataclass(frozen=True)
class Entry:
    name: str
    command: str
    source: str


def from_registry() -> list[Entry]:
    if sys.platform != "win32":
        return []
    import winreg

    places = (
        (winreg.HKEY_CURRENT_USER, "kullanıcı", winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_LOCAL_MACHINE, "tüm kullanıcılar", winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_LOCAL_MACHINE, "tüm kullanıcılar (32 bit)", winreg.KEY_WOW64_32KEY),
    )
    entries: list[Entry] = []
    for hive, source, view in places:
        try:
            with winreg.OpenKey(hive, RUN_KEY, 0, winreg.KEY_READ | view) as key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    name, value, _ = winreg.EnumValue(key, index)
                    entries.append(Entry(name, str(value), source))
        except OSError:
            continue
    return entries


def from_folders(folders: list[tuple[str, Path]]) -> list[Entry]:
    entries: list[Entry] = []
    for source, folder in folders:
        if folder.is_dir():
            entries += [Entry(f.stem, str(f), source) for f in sorted(folder.iterdir())
                        if f.is_file() and f.name.lower() != "desktop.ini"]
    return entries


def startup_folders() -> list[tuple[str, Path]]:
    tail = Path("Microsoft/Windows/Start Menu/Programs/Startup")
    return [(source, Path(os.environ[name]) / tail)
            for source, name in (("Başlangıç klasörü", "APPDATA"), ("Ortak Başlangıç klasörü", "PROGRAMDATA"))
            if os.environ.get(name)]


def list_startup() -> list[Entry]:
    """Not: Görev Zamanlayıcı ve servisler bu listede yer almaz."""
    return from_registry() + from_folders(startup_folders())
