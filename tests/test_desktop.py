import json
from pathlib import Path
from threading import Event
import time

import pypdfium2 as pdfium
from PIL import Image, ImageDraw
from pypdf import PdfReader
import pytest

from printflow.desktop import DEFAULTS, error_code, read_settings
from printflow.desktop_jobs import DesktopJobs
from printflow.enhancement import enhance
from printflow.layout import resolve_layout
from printflow.pdf_io import PrintFlowError
from printflow.pipeline import ConversionCancelled, convert_pdf, inspect_pdf, render_preview

LECTURE = Path(__file__).resolve().parents[1] / "examples" / "lecture-demo.pdf"
FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "print-rules.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("fixture", FIXTURES["layout"], ids=lambda f: f["name"])
def test_shared_auto_orientation_rules(fixture):
    sizes = [(p["width"], p["height"]) for p in fixture["sizes"]]
    assert resolve_layout(4, "auto", 10, 4, sizes).orientation == fixture["orientation"]


@pytest.mark.parametrize("fixture", FIXTURES["tones"], ids=lambda f: f["name"])
def test_shared_tone_rules(fixture):
    image = Image.new("RGB", (fixture["width"], fixture["height"]), tuple(fixture["background"]))
    draw = ImageDraw.Draw(image)
    for x, y, width, height, color in fixture["tiles"]:
        draw.rectangle((x, y, x + width - 1, y + height - 1), fill=tuple(color))
    result = enhance(image, 300, 1, 1)
    for x, y, expected in fixture["probes"]:
        assert result.getpixel((x, y)) == pytest.approx(expected, abs=2)


def test_preview_is_exported_sheet_two_and_contains_only_the_final_slide(tmp_path):
    path = tmp_path / "复习 样张.pdf"
    byte_count, sizes = inspect_pdf(LECTURE)
    assert byte_count == LECTURE.stat().st_size and len(sizes) == 5
    settings = read_settings({**DEFAULTS, "dpi": "150", "border": True}, sizes)
    assert settings.layout.orientation == "landscape"
    convert_pdf(LECTURE, path, **settings.kwargs())
    reader = PdfReader(path, strict=True)
    assert len(reader.pages) == 2
    assert list(reader.pages[1]["/Resources"]["/XObject"]) == ["/Im0"]
    proof = render_preview(LECTURE, 1, **settings.kwargs(), scale=1.0)
    with pdfium.PdfDocument(path) as pdf:
        assert len(pdf) == 2
        page = pdf[1]
        bitmap = page.render(scale=1.0)
        assert bitmap.to_pil().tobytes() == proof.tobytes()
        bitmap.close()
        page.close()


@pytest.mark.parametrize("mode", ["original", "enhanced"])
def test_cancel_during_export_does_not_publish_and_retry_works(tmp_path, mode):
    path = tmp_path / "output.pdf"
    stopped = Event()
    settings = read_settings({**DEFAULTS, "mode": mode, "dpi": "150"}, inspect_pdf(LECTURE)[1])

    def stop_after_first(done, _):
        if done == 1:
            stopped.set()

    with pytest.raises(ConversionCancelled):
        convert_pdf(LECTURE, path, **settings.kwargs(), progress=stop_after_first, cancelled=stopped.is_set)
    assert not path.exists()
    assert not list(tmp_path.glob(".printflow-*.tmp"))
    convert_pdf(LECTURE, path, **settings.kwargs())
    before = path.read_bytes()
    with pytest.raises(PrintFlowError, match="already exists") as error:
        convert_pdf(LECTURE, path, **settings.kwargs())
    assert error_code(error.value) == "exists"
    assert path.read_bytes() == before


def test_stale_worker_messages_are_discarded():
    jobs = DesktopJobs()
    started, release = Event(), Event()

    def stale(cancelled, _):
        started.set()
        assert release.wait(2)
        assert cancelled()
        return "stale preview"

    try:
        jobs.start(stale)
        assert started.wait(2)
        jobs.start(lambda *_: "current preview")
        release.set()
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if messages := list(jobs.poll()):
                break
            time.sleep(0.01)
        assert [(m.kind, m.value) for m in messages] == [("done", "current preview")]
    finally:
        release.set()
        jobs.close()


def test_bad_spacing_and_user_error_mapping():
    with pytest.raises(ValueError, match="leave no space"):
        read_settings({**DEFAULTS, "margin": "250"}, [])
    assert error_code(PrintFlowError("render engine diagnostics", code="encrypted")) == "encrypted"
    assert error_code(PrintFlowError("render engine diagnostics", code="damaged")) == "damaged"
