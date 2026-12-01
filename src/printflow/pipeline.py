"""Convert a local PDF without replacing an existing input or output file."""

from collections.abc import Callable
from math import isfinite
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_raw
from pypdf import PageObject, PdfReader, PdfWriter, Transformation
from pypdf.errors import PyPdfError
from pypdf.generic import DecodedStreamObject

from .enhancement import enhance
from .layout import Layout, Rect
from .pdf_io import PageSize, PrintFlowError, RasterPdfWriter, read_header, visible_box

MODES = ("original", "grayscale", "enhanced")
DPIS = (150, 300, 600)
Progress = Callable[[int, int], None]


def _ignore_progress(done: int, total: int) -> None:
    pass


def _page_count(count: int) -> int:
    if count == 0:
        raise PrintFlowError("The PDF contains no pages.")
    return count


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
        raise PrintFlowError("The PDF contains a page with an invalid rotation.")
    displayed = (height, width) if rotation in (90, 270) else (width, height)
    if min(width, height, page.user_unit) <= 0:
        raise PrintFlowError("The PDF contains a page with invalid dimensions.")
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
                border: bool, progress: Progress) -> None:
    reader = PdfReader(source)
    if reader.is_encrypted:
        raise PrintFlowError("The PDF is encrypted. Provide an unlocked copy to PrintFlow.")
    total = _page_count(len(reader.pages))
    writer = PdfWriter()
    writer.pdf_header = header
    progress(0, total)
    for start in range(0, total, layout.nup):
        sheet = writer.add_blank_page(*layout.sheet_size)
        borders: list[str] = []
        for index in range(start, min(start + layout.nup, total)):
            rect = _merge_page(sheet, reader.pages[index], layout, index - start)
            if border:
                borders.append(rect.border_command())
            progress(index + 1, total)
        if borders:
            contents = sheet.get_contents()
            stream = DecodedStreamObject()
            stream.set_data((contents.get_data() if contents is not None else b"")
                            + b"\n" + "".join(borders).encode("ascii"))
            sheet.replace_contents(stream)
        sheet.compress_content_streams()
    writer.write(target)


def _raster_pdf(source: BinaryIO, target: BinaryIO, layout: Layout, mode: str, dpi: int,
                contrast: float, emphasis: float, border: bool, progress: Progress) -> None:
    with pdfium.PdfDocument(source) as document:
        if pdfium_raw.FPDF_GetSecurityHandlerRevision(document) != -1:
            raise PrintFlowError("The PDF is encrypted. Provide an unlocked copy to PrintFlow.")
        total = _page_count(len(document))
        writer = RasterPdfWriter(target)
        progress(0, total)
        images: list[tuple[int, Rect]] = []
        for index in range(total):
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
            if len(images) == layout.nup or index + 1 == total:
                writer.add_sheet(layout.sheet_size, images, border)
                images.clear()
            progress(index + 1, total)
        writer.finish()


def convert_pdf(input_path: Path, output_path: Path, *, layout: Layout = Layout(),
                mode: str = "enhanced", dpi: int = 300, contrast: float = 1,
                emphasis: float = 1, border: bool = False, progress: Progress | None = None) -> None:
    """Write to a new PDF in the output directory. Progress reports source pages."""
    if mode not in MODES:
        raise ValueError("Choose original, grayscale or enhanced mode.")
    if dpi not in DPIS:
        raise ValueError("Choose 150, 300 or 600 DPI.")
    if any(not isfinite(value) or not 0 <= value <= 2 for value in (contrast, emphasis)):
        raise ValueError("Contrast and color emphasis must be between 0 and 2.")

    input_path, output_path = Path(input_path), Path(output_path)
    if os.path.lexists(output_path):
        raise PrintFlowError(f"Output already exists. Choose a new path: {output_path}")
    if not output_path.parent.is_dir():
        raise PrintFlowError(f"Output directory does not exist: {output_path.parent}")
    report_progress = progress if progress is not None else _ignore_progress

    temporary = None
    try:
        with input_path.open("rb") as source:
            header = read_header(source)
            with NamedTemporaryFile(dir=output_path.parent, prefix=".printflow-", suffix=".tmp",
                                    delete=False) as target:
                temporary = Path(target.name)
                if mode == "original":
                    _vector_pdf(source, target, header, layout, border, report_progress)
                else:
                    _raster_pdf(source, target, layout, mode, dpi, contrast, emphasis, border, report_progress)
        # Windows rename fails if the destination exists. POSIX rename would overwrite it.
        if os.name == "nt":
            temporary.rename(output_path)
        else:
            output_path.hardlink_to(temporary)
    except FileExistsError as exc:
        raise PrintFlowError(f"Output already exists. Choose a new path: {output_path}") from exc
    except pdfium.PdfiumError as exc:
        if exc.err_code in (pdfium_raw.FPDF_ERR_PASSWORD, pdfium_raw.FPDF_ERR_SECURITY):
            raise PrintFlowError("The PDF is encrypted. Provide an unlocked copy to PrintFlow.") from exc
        raise PrintFlowError(f"Could not render the PDF. It may be damaged or unsupported. {exc}") from exc
    except (PyPdfError, KeyError, TypeError, OverflowError) as exc:
        raise PrintFlowError(f"Could not read the PDF. It may be damaged or unsupported. {exc}") from exc
    except OSError as exc:
        raise PrintFlowError(f"Could not read or write the PDF. {exc}") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
