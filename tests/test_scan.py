from pathlib import Path

from wintidy.scan import find_dev_folders, folder_size, scan


def write(path: Path, size: int = 0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


def test_folder_size_counts_nested_files(tmp_path):
    write(tmp_path / "a", 10)
    write(tmp_path / "b" / "c" / "d", 5)
    assert folder_size(tmp_path) == 15


def test_only_folders_with_marker_files_are_reported(tmp_path):
    write(tmp_path / "web" / "package.json")
    write(tmp_path / "web" / "node_modules" / "lib" / "i.js", 100)
    write(tmp_path / "py" / ".venv" / "pyvenv.cfg", 1)
    write(tmp_path / "photos" / "target" / "keep.jpg", 50)  # pom.xml yok: dokunulmaz
    write(tmp_path / "notes" / "node_modules" / "x", 50)    # package.json yok
    found = {item.category for item in find_dev_folders(tmp_path)}
    assert found == {"node_modules", "Python sanal ortamı"}


def test_scan_sorts_by_size_and_skips_empty(tmp_path):
    write(tmp_path / "temp" / "f", 3)
    write(tmp_path / "root" / "package.json")
    write(tmp_path / "root" / "node_modules" / "f", 30)
    items = scan([tmp_path / "root"], env={"TEMP": str(tmp_path / "temp"), "LOCALAPPDATA": str(tmp_path / "none")})
    assert [item.size for item in items] == [30, 3]
