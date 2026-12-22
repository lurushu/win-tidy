"""Komut satırı: python -m wintidy disk | startup"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from wintidy.scan import scan
from wintidy.startup import list_startup


def human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            break
        value /= 1024
    return f"{value:.1f} {unit}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wintidy", description="Salt okunur Windows bakım raporu.")
    commands = parser.add_subparsers(dest="command", required=True)
    disk = commands.add_parser("disk", help="önbellekler ve yeniden üretilebilen klasörler")
    disk.add_argument("roots", nargs="*", type=Path, help="proje klasörleri (örn. C:\\Projeler)")
    disk.add_argument("--top", type=int, default=20)
    commands.add_parser("startup", help="oturum açılışında başlayan programlar")
    args = parser.parse_args(argv)
    if sys.stdout is not None:
        sys.stdout.reconfigure(errors="replace")

    if args.command == "disk":
        missing = [root for root in args.roots if not root.is_dir()]
        if missing:
            parser.error(f"klasör bulunamadı: {missing[0]}")
        items = scan(args.roots)
        for item in items[: args.top]:
            print(f"{human(item.size):>10}  {item.category:<28} {item.path}")
        print(f"\nToplam: {human(sum(i.size for i in items))} ({len(items)} klasör). Hiçbir şey silinmedi.")
    else:
        entries = list_startup()
        for entry in entries:
            print(f"{entry.name}  [{entry.source}]\n    {entry.command}")
        print(f"\n{len(entries)} öğe. Görev Zamanlayıcı ve servisler bu listede yok.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
