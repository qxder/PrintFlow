from math import ceil

import pytest

from printflow.layout import A4, GRIDS, POINTS_PER_MM, Layout


@pytest.mark.parametrize("nup", [1, 2, 4, 8])
@pytest.mark.parametrize("orientation", ["portrait", "landscape"])
def test_grid_bounds_order_and_no_distortion(nup, orientation):
    layout = Layout(nup, orientation, margin_mm=12, gap_mm=6)
    sheet_width, sheet_height = layout.sheet_size
    assert layout.sheet_size == (A4 if orientation == "portrait" else A4[::-1])
    columns, _ = GRIDS[orientation][nup]
    cell_width, cell_height = layout.cell_size
    margin, gap = 12 * POINTS_PER_MM, 6 * POINTS_PER_MM
    sizes = [(720, 405), (120, 900), (400, 400), (640, 480)]
    for n in range(nup):
        width, height = sizes[n % len(sizes)]
        placed = layout.place(n, width, height)
        row, column = divmod(n, columns)
        assert placed.width / placed.height == pytest.approx(width / height)
        assert placed.width == pytest.approx(min(cell_width, cell_height * width / height))
        assert placed.x + placed.width / 2 == pytest.approx(margin + (cell_width + gap) * column + cell_width / 2)
        assert placed.y + placed.height / 2 == pytest.approx(
            sheet_height - margin - (cell_height + gap) * row - cell_height / 2
        )
        assert placed.x + placed.width <= sheet_width - margin + 1e-7


@pytest.mark.parametrize("changes", [{"nup": 3}, {"orientation": "north"}, {"margin_mm": 150},
                                    {"nup": 4, "gap_mm": 300}, {"margin_mm": -1}, {"gap_mm": float("nan")}])
def test_invalid_layout(changes):
    with pytest.raises(ValueError):
        Layout(**changes)
