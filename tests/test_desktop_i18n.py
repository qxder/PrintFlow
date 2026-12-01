import tkinter as tk
import time
from pathlib import Path

import pytest

from printflow import desktop
from printflow.locales import CATALOGS, resolve_language

LECTURE = Path(__file__).resolve().parents[1] / "examples" / "lecture-demo.pdf"
ENCRYPTED = Path(__file__).parent / "fixtures" / "encrypted.pdf"


@pytest.mark.parametrize(("preference", "locales", "expected"), [
    (None, ("zh_CN",), "zh"),
    (None, ("en-GB", "zh-CN"), "en"),
    (None, ("ja_JP.UTF-8", "zh-Hant-TW"), "zh"),
    ("invalid", ("fr-FR",), "en"),
    ("en", ("zh_CN",), "en"),
    ("zh", ("en_US",), "zh"),
])
def test_resolve_language(preference, locales, expected):
    assert resolve_language(preference, locales) == expected


def test_desktop_catalogs_have_matching_keys():
    english = CATALOGS["en"]
    for catalog in CATALOGS.values():
        assert catalog.TEXT.keys() == english.TEXT.keys()
        assert all(value.strip() for value in catalog.TEXT.values())
        assert len(catalog.HELP) == len(english.HELP)


def test_live_desktop_language_switch_and_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("PRINTFLOW_CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(desktop, "system_languages", lambda: ("zh_CN",))
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")
    app = desktop.Desktop(root, "")
    try:
        root.update()
        assert app.language == "zh"
        assert app.language_picker.get() == "简体中文"
        assert app.export_button.cget("text") == "导出 PDF"
        app.open_source(LECTURE)
        deadline = time.monotonic() + 15
        while app.image is None and time.monotonic() < deadline:
            root.update()
            time.sleep(0.02)
        assert app.image is not None
        image = app.image
        app.show_help()
        assert app.help_window.title() == "PrintFlow 快速入门"
        app.notice = "exporting"
        app.progress_counts = (2, 5)
        app.language_picker.current(0)
        app.language_picker.event_generate("<<ComboboxSelected>>")
        root.update()

        assert app.image is image and app.source == LECTURE
        assert app.language_picker.get() == "English"
        assert app.export_button.cget("text") == "Export PDF"
        assert app.help_window.title() == "PrintFlow quick start"
        assert app.status.cget("text") == "Exporting PDF… 2/5"
        assert float(app.progress.cget("value")) == 2
        assert desktop.load_preferences(app.path)["language"] == "en"
    finally:
        app.close()

    reopened = desktop.Desktop(tk.Tk(), "")
    try:
        assert reopened.language == "en"
        assert reopened.export_button.cget("text") == "Export PDF"
        reopened.open_source(ENCRYPTED)
        deadline = time.monotonic() + 10
        while reopened.failure is None and time.monotonic() < deadline:
            reopened.root.update()
            time.sleep(0.02)
        assert reopened.failure == "encrypted"
        assert reopened.status.cget("text") == "This PDF is encrypted. Choose an unlocked copy."
        reopened.language_picker.current(1)
        reopened.language_picker.event_generate("<<ComboboxSelected>>")
        assert reopened.export_button.cget("text") == "导出 PDF"
        assert reopened.status.cget("text") == "PDF 已加密，请使用已解锁的副本。"
        assert desktop.load_preferences(reopened.path)["language"] == "zh"
    finally:
        reopened.close()
