"""Fit displayed PDF pages into an A4 grid in PDF points."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite, sqrt

POINTS_PER_MM = 72 / 25.4
A4 = (210 * POINTS_PER_MM, 297 * POINTS_PER_MM)
GRIDS = {
    "portrait": {1: (1, 1), 2: (1, 2), 4: (2, 2), 8: (2, 4)},
    "landscape": {1: (1, 1), 2: (2, 1), 4: (2, 2), 8: (4, 2)},
}


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    width: float
    height: float

    def border_command(self) -> str:
        # Keep the half-point stroke inside the source's bounds.
        if min(self.width, self.height) <= 0.5:
            return ""
        return (
            f"q 0.55 G 0.5 w {self.x + 0.25:.6f} {self.y + 0.25:.6f} "
            f"{self.width - 0.5:.6f} {self.height - 0.5:.6f} re S Q\n"
        )


@dataclass(frozen=True)
class Layout:
    nup: int = 1
    orientation: str = "portrait"
    margin_mm: float = 10
    gap_mm: float = 4

    def __post_init__(self) -> None:
        if self.orientation not in GRIDS or self.nup not in GRIDS[self.orientation]:
            raise ValueError("Choose 1, 2, 4 or 8 pages per sheet and portrait or landscape.")
        if any(not isfinite(value) or value < 0 for value in (self.margin_mm, self.gap_mm)):
            raise ValueError("Margin and gap must be finite, non-negative millimetres.")
        if min(self.cell_size) <= 0:
            raise ValueError("Margin and gap leave no space for pages on the A4 sheet.")

    @property
    def sheet_size(self) -> tuple[float, float]:
        return A4 if self.orientation == "portrait" else A4[::-1]

    @property
    def cell_size(self) -> tuple[float, float]:
        columns, rows = GRIDS[self.orientation][self.nup]
        width, height = self.sheet_size
        margin, gap = self.margin_mm * POINTS_PER_MM, self.gap_mm * POINTS_PER_MM
        return ((width - 2 * margin - (columns - 1) * gap) / columns,
                (height - 2 * margin - (rows - 1) * gap) / rows)

    def place(self, slot: int, width: float, height: float) -> Rect:
        columns, _ = GRIDS[self.orientation][self.nup]
        row, column = divmod(slot, columns)
        cell_width, cell_height = self.cell_size
        margin, gap = self.margin_mm * POINTS_PER_MM, self.gap_mm * POINTS_PER_MM
        scale = min(cell_width / width, cell_height / height)
        placed_width, placed_height = width * scale, height * scale
        x = margin + column * (cell_width + gap) + (cell_width - placed_width) / 2
        y = self.sheet_size[1] - margin - row * (cell_height + gap) - cell_height
        return Rect(x, y + (cell_height - placed_height) / 2, placed_width, placed_height)


def resolve_layout(nup: int, orientation: str, margin: float, gap: float,
                   sizes: Sequence[tuple[float, float]]) -> Layout:
    """Favor legibility across pages, then total content area, with a stable portrait tie."""
    if orientation != "auto":
        return Layout(nup, orientation, margin, gap)
    candidates = []
    for direction in GRIDS:
        try:
            candidates.append(Layout(nup, direction, margin, gap))
        except ValueError:
            continue
    if not candidates:
        raise ValueError("Margin and gap leave no space for pages on the A4 sheet.")
    if len(candidates) == 1:
        return candidates[0]
    portrait, landscape = candidates
    readable = area = available = 0.0
    for width, height in sizes:
        p, l = portrait.place(0, width, height), landscape.place(0, width, height)
        pa, la = p.width * p.height, l.width * l.height
        best = max(pa, la)
        readable += sqrt(la / best) - sqrt(pa / best)
        area += la - pa
        available += best
    score = 0.75 * readable / len(sizes) + 0.25 * area / available if sizes else 0
    return landscape if score > 1e-9 else portrait
