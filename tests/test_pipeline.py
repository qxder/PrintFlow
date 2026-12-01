from pathlib import Path
import subprocess
import sys

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, RectangleObject
import pytest

from printflow.cli import main
from printflow.layout import A4, Layout
from printflow.pdf_io import PageSize, PrintFlowError
from printflow.pipeline import convert_pdf

LECTURE = Path(__file__).resolve().parents[1] / "examples" / "lecture-demo.pdf"


def simple_pdf(path: Path, pages: int = 1, password: str | None = None, rotate: bool = False) -> Path:
    writer = PdfWriter()
    for index in range(pages):
        page = writer.add_blank_page(320, 200)
        fonts = DictionaryObject({NameObject("/F1"): DictionaryObject({
            NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
        contents = DecodedStreamObject()
        contents.set_data(f"0.95 0.6 0.6 rg 20 20 240 150 re f 0 g BT /F1 20 Tf 40 60 Td (Slide {index + 1}) Tj ET".encode())
        page.replace_contents(contents)
        if rotate:
            page.cropbox = RectangleObject((20, 20, 260, 170))
            page.rotate(90)
    if password is not None:
        writer.encrypt(password)
    writer.write(path)
    return path


@pytest.mark.parametrize("nup,expected", [(1, 5), (2, 3), (4, 2), (8, 1)])
@pytest.mark.parametrize("orientation", ["portrait", "landscape"])
@pytest.mark.parametrize("mode", ["original", "grayscale"])
def test_modes_create_a4_sheets_in_order_with_partial_last_sheet(tmp_path, nup, expected, orientation, mode):
    output = tmp_path / "handout.pdf"
    seen = []
    convert_pdf(LECTURE, output, mode=mode, dpi=150, layout=Layout(nup, orientation), border=True,
                progress=lambda done, total: seen.append((done, total)))
    assert seen == [(i, 5) for i in range(6)]
    reader = PdfReader(output, strict=True)
    assert len(reader.pages) == expected
    size = A4 if orientation == "portrait" else A4[::-1]
    for index, page in enumerate(reader.pages):
        assert (float(page.mediabox.width), float(page.mediabox.height)) == pytest.approx(size, abs=1e-4)
        occupants = min(nup, 5 - index * nup)
        operations = [command for _, command in page.get_contents().operations]
        assert operations.count(b"S") >= occupants
        if mode == "original":
            assert operations.count(b"Tj") >= occupants
            text = page.extract_text()
            slide_titles = ("Compare heat paths", "Why a thermos works", "Sketch a cooling curve",
                            "Test one variable", "Quick review")
            positions = [text.index(title) for title in slide_titles[index * nup:index * nup + occupants]]
            assert positions == sorted(positions)
        else:
            assert operations.count(b"Do") == occupants
            assert operations.count(b"S") == occupants
            assert page.extract_text() == ""
    with pdfium.PdfDocument(output) as rendered:
        assert len(rendered) == expected


@pytest.mark.parametrize("mode", ["original", "grayscale", "enhanced"])
def test_cli_handles_chinese_paths_and_source_is_unchanged(tmp_path, capsys, mode):
    directory = tmp_path / "期末 复习"
    directory.mkdir()
    source = simple_pdf(directory / "课堂 笔记.pdf")
    before = source.read_bytes()
    assert main([str(source), "--mode", mode, "--dpi", "150"]) == 0
    output = source.with_name("课堂 笔记-printflow.pdf")
    assert len(PdfReader(output, strict=True).pages) == 1
    assert source.read_bytes() == before
    stdout, stderr = capsys.readouterr()
    assert "Saved" in stdout and "Processing pages: 1/1" in stderr
    assert main([str(source), "-o", str(source)]) == 1
    assert main([str(source)]) == 1
    assert "already exists" in capsys.readouterr().err
    assert source.read_bytes() == before


@pytest.mark.parametrize("mode", ["grayscale", "enhanced", "original"])
def test_invalid_pdf_and_encrypted_inputs(tmp_path, mode):
    invalid = tmp_path / "invalid.pdf"
    invalid.write_bytes(b"not a PDF")
    damaged = tmp_path / "broken.pdf"
    damaged.write_bytes(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog\n")
    locked = simple_pdf(tmp_path / "locked.pdf", password="example")
    empty_password = simple_pdf(tmp_path / "restricted.pdf", password="")
    output = tmp_path / "output.pdf"
    for source, message in [(invalid, "valid PDF|damaged"), (damaged, "damaged"), (locked, "encrypted"),
                            (empty_password, "encrypted")]:
        with pytest.raises(PrintFlowError, match=message):
            convert_pdf(source, output, mode=mode)
        assert not output.exists()
        assert list(tmp_path.glob(".printflow-*")) == []


@pytest.mark.parametrize("option", [["--nup", "3"], ["--dpi", "450"], ["--mode", "color"],
                                    ["--emphasis", "nan"], ["--contrast", "2.1"], ["--gap", "-1"]])
def test_invalid_cli_options(option, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["input.pdf", *option])
    assert exc.value.code == 2
    assert "error:" in capsys.readouterr().err


@pytest.mark.parametrize("mode", ["original", "grayscale", "enhanced"])
def test_crop_and_rotation_match_displayed_page(tmp_path, mode):
    source = simple_pdf(tmp_path / "cropped.pdf", rotate=True)
    target = tmp_path / "rotated.pdf"
    convert_pdf(source, target, mode=mode, dpi=150)
    with pdfium.PdfDocument(target) as document:
        page = document[0]
        bitmap = page.render(scale=1)
        image = bitmap.to_pil().convert("L")
        x, y = image.size
        rect = Layout().place(0, 150, 240)
        assert image.getpixel((x // 2, y // 2)) < 225
        assert image.getpixel((int(rect.x - 3), y // 2)) == 255
        assert image.getpixel((x // 2, int(y - rect.y + 3))) == 255
    assert PageSize(150, 240).orientation == "portrait"


@pytest.mark.parametrize("dpi", [150, 300, 600])
def test_export_renders_at_final_paper_dpi(tmp_path, dpi):
    source = simple_pdf(tmp_path / "source.pdf")
    output = tmp_path / "raster.pdf"
    layout = Layout(nup=8, orientation="landscape")
    convert_pdf(source, output, mode="enhanced", layout=layout, dpi=dpi)
    page = PdfReader(output).pages[0]
    image = page["/Resources"]["/XObject"]["/Im0"].get_object()
    rect = layout.place(0, 320, 200)
    assert image["/Width"] == pytest.approx(rect.width * dpi / 72, abs=1)
    assert image["/Height"] == pytest.approx(rect.height * dpi / 72, abs=1)
    assert image["/ColorSpace"] == "/DeviceGray"


def test_raster_exports_have_expected_tones(tmp_path):
    layout = Layout(nup=4, orientation="landscape")
    sources = [(720, 405), (720, 405)]
    tones = {}
    for mode in ("grayscale", "enhanced"):
        output = tmp_path / f"{mode}.pdf"
        convert_pdf(LECTURE, output, mode=mode, dpi=150, layout=layout)
        with pdfium.PdfDocument(output) as document:
            page = document[0]
            bitmap = page.render(scale=2)
            try:
                image = bitmap.to_pil()
                tones[mode] = []
                for index, size in enumerate(sources):
                    rect = layout.place(index, *size)
                    x = round((rect.x + rect.width * 0.45) * 2)
                    y = round((layout.sheet_size[1] - rect.y - rect.height * 0.49) * 2)
                    red, green, blue = image.getpixel((x, y))
                    assert red == green == blue
                    tones[mode].append(red)
            finally:
                bitmap.close()
                page.close()
    assert tones["grayscale"][0] >= 245 and tones["enhanced"][0] >= 245
    assert tones["grayscale"][1] <= 60 and tones["enhanced"][1] >= 245


def test_mid_run_destination_collision_cannot_replace_file(tmp_path):
    source = simple_pdf(tmp_path / "source.pdf")
    output = tmp_path / "output.pdf"

    def occupy_destination(done, total):
        if done == total:
            output.write_bytes(b"another process owns this path")

    with pytest.raises(PrintFlowError, match="already exists"):
        convert_pdf(source, output, mode="grayscale", progress=occupy_destination)
    assert output.read_bytes() == b"another process owns this path"
    assert list(tmp_path.glob(".printflow-*")) == []


@pytest.mark.skipif(sys.platform not in ("win32", "linux"), reason="peak RSS probe supports Windows and Linux")
def test_many_600_dpi_pages_keep_working_memory_bounded(tmp_path):
    source = simple_pdf(tmp_path / "many-pages.pdf", pages=14)
    output = tmp_path / "large-output.pdf"
    probe = r"""
import ctypes
from pathlib import Path
import sys
from printflow.pipeline import convert_pdf
from printflow.layout import Layout

def peak_rss():
    if sys.platform == 'linux':
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    class Counters(ctypes.Structure):
        _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong),
                    ('peak', ctypes.c_size_t), ('other', ctypes.c_size_t * 7)]
    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(counters), counters.size)
    return counters.peak

def progress(done, total):
    if done == total // 2:
        temporary, = Path(sys.argv[2]).parent.glob('.printflow-*')
        assert temporary.stat().st_size > 10_000, 'PDF must be written before all pages are read'

before = peak_rss()
convert_pdf(Path(sys.argv[1]), Path(sys.argv[2]), mode='grayscale', dpi=600,
            layout=Layout(orientation='landscape', margin_mm=0), progress=progress)
print(peak_rss() - before)
"""
    child = subprocess.run([sys.executable, "-c", probe, str(source), str(output)],
                           capture_output=True, text=True, check=True, timeout=90)
    assert int(child.stdout) < 200 * 1024 ** 2
    assert len(PdfReader(output).pages) == 14
