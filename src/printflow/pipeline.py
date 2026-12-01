"""Convert a local PDF without replacing an existing input or output file."""

from collections.abc import Callable
from contextlib import contextmanager
from io import BytesIO
from math import isfinite
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_raw
from PIL import Image
from pypdf import PageObject, PdfReader, PdfWriter, Transformation
from pypdf.errors import PyPdfError
from pypdf.generic import DecodedStreamObject

from .enhancement import enhance
from .layout import Layout, Rect
from .pdf_io import PageSize, PrintFlowError, RasterPdfWriter, read_header, visible_box

MODES = ("original", "grayscale", "enhanced")
DPIS = (150, 300, 600)
Progress = Callable[[int, int], None]
CancelCheck = Callable[[], bool]


class ConversionCancelled(PrintFlowError):
    """A user stopped the job before the output file was published."""


def check_cancelled(cancelled: CancelCheck | None) -> None:
    if cancelled is not None and cancelled():
        raise ConversionCancelled("The operation was cancelled.")


def _page_count(count: int) -> int:
    if count == 0:
        raise PrintFlowError("The PDF contains no pages.", code="empty_pdf")
    return count


@contextmanager
def _render_document(source: BinaryIO):
    try:
        with pdfium.PdfDocument(source) as document:
            if pdfium_raw.FPDF_GetSecurityHandlerRevision(document) != -1:
                raise PrintFlowError("The PDF is encrypted. Provide an unlocked copy to PrintFlow.", code="encrypted")
            yield document
    except pdfium.PdfiumError as exc:
        if exc.err_code in (pdfium_raw.FPDF_ERR_PASSWORD, pdfium_raw.FPDF_ERR_SECURITY):
            raise PrintFlowError("The PDF is encrypted. Provide an unlocked copy to PrintFlow.", code="encrypted") from exc
        raise PrintFlowError(f"Could not render the PDF. It may be damaged or unsupported. {exc}",
                             code="damaged") from exc


def inspect_pdf(path: Path, cancelled: CancelCheck | None = None) -> tuple[int, list[tuple[float, float]]]:
    """Return file size and displayed page sizes without rendering pages."""
    try:
        with Path(path).open("rb") as source:
            read_header(source)
            with _render_document(source) as doc:
                sizes = []
                for index in range(_page_count(len(doc))):
                    check_cancelled(cancelled)
                    page = doc[index]
                    try:
                        size = PageSize(*page.get_size())
                        sizes.append((size.width, size.height))
                    finally:
                        page.close()
                return os.fstat(source.fileno()).st_size, sizes
    except OSError as exc:
        code = "source_missing" if isinstance(exc, FileNotFoundError) else "read_failed"
        raise PrintFlowError(f"Could not read the PDF. {exc}", code=code) from exc


def _page_range(count: int, nup: int, sheet: int | None) -> range:
    if sheet is None:
        return range(count)
    start = sheet * nup
    if not 0 <= start < count:
        raise PrintFlowError("The requested preview sheet does not exist.", code="preview_unavailable")
    return range(start, min(start + nup, count))


def _merge_page(sheet: PageObject, page: PageObject, layout: Layout, slot: int) -> Rect:
    box = visible_box(page)
    width, height = float(box.width), float(box.height)
    rotation = page.rotation % 360
    matrices = {
        0: (1, 0, 0, 1, 0, 0),
        90: (0, -1, 1, 0, 0, width),
        180: (-1, 0, 0, -1, width, height),
        270: (0, 1, -1, 0, height, 0),
    }
    if rotation not in matrices:
        raise PrintFlowError("The PDF contains a page with an invalid rotation.", code="page_geometry")
    displayed = (height, width) if rotation in (90, 270) else (width, height)
    if min(width, height, page.user_unit) <= 0:
        raise PrintFlowError("The PDF contains a page with invalid dimensions.", code="page_geometry")
    size = PageSize(displayed[0] * page.user_unit, displayed[1] * page.user_unit)
    rect = layout.place(slot, size.width, size.height)
    transform = (Transformation().translate(-float(box.left), -float(box.bottom))
                 .transform(Transformation(matrices[rotation])).scale(rect.width / displayed[0])
                 .translate(rect.x, rect.y))
    # Merge clipped drawing commands and resources. Interactive objects are outside the print layout.
    page.cropbox = box
    page.pop("/Annots", None)
    sheet.merge_transformed_page(page, transform)
    return rect


def _vector_pdf(source: BinaryIO, target: BinaryIO, header: bytes, layout: Layout,
                border: bool, progress: Progress, sheet_index: int | None) -> None:
    reader = PdfReader(source)
    if reader.is_encrypted:
        raise PrintFlowError("The PDF is encrypted. Provide an unlocked copy to PrintFlow.", code="encrypted")
    pages = _page_range(_page_count(len(reader.pages)), layout.nup, sheet_index)
    total = len(pages)
    writer = PdfWriter()
    writer.pdf_header = header
    progress(0, total)
    for start in range(pages.start, pages.stop, layout.nup):
        sheet = writer.add_blank_page(*layout.sheet_size)
        borders: list[str] = []
        for index in range(start, min(start + layout.nup, pages.stop)):
            rect = _merge_page(sheet, reader.pages[index], layout, index - start)
            if border:
                borders.append(rect.border_command())
            progress(index - pages.start + 1, total)
        if borders:
            contents = sheet.get_contents()
            stream = DecodedStreamObject()
            stream.set_data((contents.get_data() if contents is not None else b"")
                            + b"\n" + "".join(borders).encode("ascii"))
            sheet.replace_contents(stream)
        sheet.compress_content_streams()
    writer.write(target)


def _raster_pdf(source: BinaryIO, target: BinaryIO, layout: Layout, mode: str, dpi: int,
                contrast: float, emphasis: float, border: bool, progress: Progress, sheet_index: int | None) -> None:
    with _render_document(source) as document:
        pages = _page_range(_page_count(len(document)), layout.nup, sheet_index)
        total = len(pages)
        writer = RasterPdfWriter(target)
        progress(0, total)
        images: list[tuple[int, Rect]] = []
        for index in pages:
            page = document[index]
            try:
                size = PageSize(*page.get_size())
                rect = layout.place(index % layout.nup, size.width, size.height)
                scale = rect.width / size.width * dpi / 72
                bitmap = page.render(scale=scale, grayscale=mode == "grayscale", draw_annots=False,
                                     prefer_bgrx=True, rev_byteorder=True, limit_image_cache=True)
                try:
                    with bitmap.to_pil() as pixels:
                        if mode == "enhanced":
                            with enhance(pixels, dpi, contrast, emphasis) as enhanced:
                                image = writer.add_image(enhanced)
                        else:
                            image = writer.add_image(pixels)
                    images.append((image, rect))
                finally:
                    bitmap.close()
            finally:
                page.close()
            if len(images) == layout.nup or index + 1 == pages.stop:
                writer.add_sheet(layout.sheet_size, images, border)
                images.clear()
            progress(index - pages.start + 1, total)
        writer.finish()


def _write_pdf(source: BinaryIO, target: BinaryIO, header: bytes, layout: Layout, mode: str, dpi: int,
               contrast: float, emphasis: float, border: bool, progress: Progress,
               sheet_index: int | None = None) -> None:
    try:
        if mode == "original":
            _vector_pdf(source, target, header, layout, border, progress, sheet_index)
        else:
            _raster_pdf(source, target, layout, mode, dpi, contrast, emphasis, border, progress, sheet_index)
    except (PyPdfError, KeyError, TypeError, OverflowError) as exc:
        raise PrintFlowError(f"Could not read the PDF. It may be damaged or unsupported. {exc}", code="damaged") from exc


def render_preview(input_path: Path, sheet: int, *, layout: Layout, mode: str, dpi: int, contrast: float,
                   emphasis: float, border: bool, scale: float, cancelled: CancelCheck | None = None) -> Image.Image:
    """Produce and render the requested sheet with the same engine as file export."""
    def progress(done: int, total: int) -> None:
        check_cancelled(cancelled)

    with Path(input_path).open("rb") as source, BytesIO() as preview:
        header = read_header(source)
        _write_pdf(source, preview, header, layout, mode, dpi, contrast, emphasis, border, progress, sheet)
        check_cancelled(cancelled)
        preview.seek(0)
        with _render_document(preview) as document:
            page = document[0]
            try:
                bitmap = page.render(scale=scale, limit_image_cache=True)
                try:
                    return bitmap.to_pil().copy()
                finally:
                    bitmap.close()
            finally:
                page.close()


def convert_pdf(input_path: Path, output_path: Path, *, layout: Layout = Layout(),
                mode: str = "enhanced", dpi: int = 300, contrast: float = 1,
                emphasis: float = 1, border: bool = False, progress: Progress | None = None,
                cancelled: CancelCheck | None = None) -> None:
    """Write to a new PDF in the output directory. Progress reports source pages."""
    if mode not in MODES:
        raise ValueError("Choose original, grayscale or enhanced mode.")
    if dpi not in DPIS:
        raise ValueError("Choose 150, 300 or 600 DPI.")
    if any(not isfinite(value) or not 0 <= value <= 2 for value in (contrast, emphasis)):
        raise ValueError("Contrast and color emphasis must be between 0 and 2.")

    input_path, output_path = Path(input_path), Path(output_path)
    if os.path.lexists(output_path):
        raise PrintFlowError(f"Output already exists. Choose a new path: {output_path}", code="exists")
    if not output_path.parent.is_dir():
        raise PrintFlowError(f"Output directory does not exist: {output_path.parent}", code="directory")
    def report_progress(done: int, total: int) -> None:
        check_cancelled(cancelled)
        if progress is not None:
            progress(done, total)

    temporary = None
    try:
        with input_path.open("rb") as source:
            header = read_header(source)
            with NamedTemporaryFile(dir=output_path.parent, prefix=".printflow-", suffix=".tmp",
                                    delete=False) as target:
                temporary = Path(target.name)
                _write_pdf(source, target, header, layout, mode, dpi, contrast, emphasis, border, report_progress)
        check_cancelled(cancelled)
        # Windows rename fails if the destination exists. POSIX rename would overwrite it.
        if os.name == "nt":
            temporary.rename(output_path)
        else:
            output_path.hardlink_to(temporary)
    except FileExistsError as exc:
        raise PrintFlowError(f"Output already exists. Choose a new path: {output_path}", code="exists") from exc
    except OSError as exc:
        raise PrintFlowError(f"Could not read or write the PDF. {exc}", code="io") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
