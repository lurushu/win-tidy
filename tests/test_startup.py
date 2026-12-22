from wintidy.startup import from_folders


def test_folder_entries_skip_desktop_ini_and_missing_folders(tmp_path):
    (tmp_path / "Tool.lnk").write_bytes(b"")
    (tmp_path / "desktop.ini").write_bytes(b"")
    entries = from_folders([("klasör", tmp_path), ("yok", tmp_path / "missing")])
    assert [(e.name, e.source) for e in entries] == [("Tool", "klasör")]
