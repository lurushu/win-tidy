"""Komut satırı: python -m wintidy disk | startup | clean"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from wintidy.clean import default_targets, execute, make_plan
from wintidy.scan import scan
from wintidy.startup import list_startup


def human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            break
        value /= 1024
    return f"{value:.1f} {unit}"


def log_directory() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home() / ".local" / "share") / "win-tidy"


def run_clean(dry_run: bool, targets=None, ask=input, interactive: bool | None = None) -> int:
    """Her kategori için ayrı onay ister. Onayı atlayan bir seçenek bilerek yoktur."""
    if interactive is None:
        interactive = bool(sys.stdin and sys.stdin.isatty() and sys.stdout and sys.stdout.isatty())
    plans = [make_plan(*target) for target in (default_targets() if targets is None else targets)]
    plans = [plan for plan in plans if plan.files]
    if not plans:
        print("Silinecek bir şey bulunamadı.")
        return 0
    for plan in plans:
        print(f"\n{plan.category}: {len(plan.files)} dosya, {human(plan.size)}\n  {plan.root}")
        for name, size in plan.largest_folders():
            print(f"    {human(size):>10}  {name}")
        if dry_run:
            continue
        if not interactive:
            print("  Etkileşimli terminal yok; onay alınamadığı için silinmedi.")
            continue
        try:
            answer = ask("  KALICI olarak silinsin mi? (Geri Dönüşüm Kutusu'na gitmez) Onaylamak için 'evet' yazın: ")
        except (EOFError, KeyboardInterrupt):
            print("\nİptal edildi.")
            return 1
        if answer.strip().lower() != "evet":
            print("  Atlandı.")
            continue
        folder = log_directory()
        folder.mkdir(parents=True, exist_ok=True)
        log_path = folder / f"clean-{time.strftime('%Y%m%d-%H%M%S')}.log"
        with log_path.open("a", encoding="utf-8", errors="replace") as log:
            deleted, freed, skipped = execute(plan, log)
        print(f"  {deleted} dosya silindi, {human(freed)} boşaldı, {skipped} atlandı.\n  Kayıt: {log_path}")
    if dry_run:
        print("\nDeneme modu: hiçbir şey silinmedi.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wintidy", description="Windows bakım raporu ve onaylı temizlik.")
    commands = parser.add_subparsers(dest="command", required=True)
    disk = commands.add_parser("disk", help="önbellekler ve yeniden üretilebilen klasörler")
    disk.add_argument("roots", nargs="*", type=Path, help="proje klasörleri (örn. C:\\Projeler)")
    disk.add_argument("--top", type=int, default=20)
    commands.add_parser("startup", help="oturum açılışında başlayan programlar")
    clean = commands.add_parser("clean", help="önbellek ve eski geçici dosyaları onayla sil")
    clean.add_argument("--dry-run", action="store_true", help="yalnızca göster, hiç sorma ve silme")
    args = parser.parse_args(argv)
    if sys.stdout is not None:
        sys.stdout.reconfigure(errors="replace")

    if args.command == "clean":
        return run_clean(args.dry_run)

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
