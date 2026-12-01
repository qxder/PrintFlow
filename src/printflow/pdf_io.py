"""PDF input validation and PDF output primitives."""

from dataclasses import dataclass
from math import isfinite
import re
from typing import BinaryIO
import zlib

from PIL import Image
from pypdf import PageObject
from pypdf.generic import RectangleObject

from .layout import Rect


class PrintFlowError(Exception):
    """A document or filesystem problem that can be shown to the CLI user."""

    def __init__(self, message: str, *, code: str = "failure") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class PageSize:
    width: float
    height: float

    def __post_init__(self) -> None:
        if any(not isfinite(value) or value <= 0 for value in (self.width, self.height)):
            raise PrintFlowError("The PDF contains a page with invalid dimensions.", code="page_geometry")

    @property
    def orientation(self) -> str:
        if self.width == self.height:
            return "square"
        return "landscape" if self.width > self.height else "portrait"


def read_header(source: BinaryIO) -> bytes:
    match = re.search(rb"%PDF-[0-9]\.[0-9]", source.read(1024))
    if match is None:
        raise PrintFlowError("The input is not a valid PDF or its header is damaged.", code="damaged")
    source.seek(0)
    return match.group()


def visible_box(page: PageObject) -> RectangleObject:
    """Match the displayed page by intersecting the CropBox with the MediaBox."""
    crop, media = page.cropbox, page.mediabox
    return RectangleObject((max(crop.left, media.left), max(crop.bottom, media.bottom),
                            min(crop.right, media.right), min(crop.top, media.top)))


class RasterPdfWriter:
    """Write 8-bit gray image objects and sheet contents directly to a seekable file."""

    def __init__(self, stream: BinaryIO) -> None:
        self.stream = stream
        # Objects 1 and 2 are the catalog and page tree. Pages can refer to both before they're written.
        self.offsets = [0, 0, 0]
        self.pages: list[int] = []
        stream.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

    def _object(self, body: bytes, payload: bytes | None = None, number: int | None = None) -> int:
        offset = self.stream.tell()
        if number is None:
            number = len(self.offsets)
            self.offsets.append(offset)
        else:
            self.offsets[number] = offset
        self.stream.write(f"{number} 0 obj\n".encode("ascii"))
        self.stream.write(body)
        if payload is not None:
            self.stream.write(b"\nstream\n")
            self.stream.write(payload)
            self.stream.write(b"\nendstream")
        self.stream.write(b"\nendobj\n")
        return number

    def add_image(self, image: Image.Image) -> int:
        data = zlib.compress(image.tobytes(), level=4)
        return self._object(
            (f"<< /Type /XObject /Subtype /Image /Width {image.width} /Height {image.height} "
             f"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length {len(data)} >>")
            .encode("ascii"), data,
        )

    def add_sheet(self, size: tuple[float, float], images: list[tuple[int, Rect]], border: bool) -> None:
        commands, resources = [], []
        for index, (image, rect) in enumerate(images):
            name = f"/Im{index}"
            resources.append(f"{name} {image} 0 R")
            commands.append(f"q {rect.width:.6f} 0 0 {rect.height:.6f} {rect.x:.6f} {rect.y:.6f} cm {name} Do Q\n")
            if border:
                commands.append(rect.border_command())
        data = "".join(commands).encode("ascii")
        contents = self._object(f"<< /Length {len(data)} >>".encode("ascii"), data)
        width, height = size
        page = self._object(
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width:.6f} {height:.6f}] "
             f"/Resources << /XObject << {' '.join(resources)} >> >> /Contents {contents} 0 R >>").encode("ascii")
        )
        self.pages.append(page)

    def finish(self) -> None:
        self._object(b"<< /Type /Catalog /Pages 2 0 R >>", number=1)
        kids = " ".join(f"{page} 0 R" for page in self.pages)
        self._object(f"<< /Type /Pages /Count {len(self.pages)} /Kids [{kids}] >>".encode("ascii"), number=2)
        start = self.stream.tell()
        count = len(self.offsets)
        if start >= 10_000_000_000:
            raise PrintFlowError("The raster output exceeds the 10 GB PDF limit. Split the input or lower the DPI.",
                                 code="output_limit")
        self.stream.write(f"xref\n0 {count}\n0000000000 65535 f \n".encode("ascii"))
        for offset in self.offsets[1:]:
            self.stream.write(f"{offset:010d} 00000 n \n".encode("ascii"))
        self.stream.write(f"trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode("ascii"))
