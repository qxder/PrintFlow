"""Generate original bilingual lecture slides, printable PDFs, and a comparison image."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import pypdfium2 as pdfium
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from printflow.layout import Layout
from printflow.pipeline import MODES, convert_pdf

SIZES = [(720, 405), (720, 405), (480, 600), (640, 480), (720, 405)]
INK = "#182334"


def text(pdf, x, y, words, size, color=INK, font="Helvetica"):
    pdf.setFillColor(HexColor(color))
    if font == "NotoSC":
        # The variable font's default instance is thin. Add a fine matching stroke for handouts.
        pdf.saveState()
        pdf.setStrokeColor(HexColor(color))
        pdf.setLineWidth(0.32)
        line = pdf.beginText(x, y)
        line.setFont(font, size)
        line.setTextRenderMode(2)
        line.textOut(words)
        pdf.drawText(line)
        pdf.restoreState()
    else:
        pdf.setFont(font, size)
        pdf.drawString(x, y, words)


def block(pdf, x, y, w, h, color):
    pdf.setFillColor(HexColor(color))
    pdf.rect(x, y, w, h, stroke=0, fill=1)


def heading(pdf, title, chinese, width, height, number, dark=False):
    ink = "#f7faff" if dark else INK
    accent = "#9bb6ee" if dark else "#375478"
    text(pdf, 38, height - 45, "INTRO TO PHYSICS / HEAT TRANSFER", 12, accent, "Helvetica-Bold")
    text(pdf, 38, height - 88, title, 33, ink, "Helvetica-Bold")
    text(pdf, 39, height - 117, chinese, 20, ink, "NotoSC")
    text(pdf, 38, 26, "PrintFlow • Original teaching example", 11, accent)
    text(pdf, width - 57, 26, f"{number:02d}", 11, accent)


def draw_lecture(path: Path, font: Path) -> None:
    pdfmetrics.registerFont(TTFont("NotoSC", str(font)))
    with path.open("xb") as stream:
        pdf = Canvas(stream, pagesize=SIZES[0], invariant=True)
        pdf.setTitle("Heat Transfer / PrintFlow Demo Lecture")
        pdf.setAuthor("PrintFlow contributors")

        heading(pdf, "Compare heat paths", "比较热量传递路径", *SIZES[0], 1)
        text(pdf, 39, 251, "Heat moves from warmer to cooler regions.", 14, "#151515")
        text(pdf, 39, 215, "Red: conduction through a solid", 16, "#bc5c65", "Helvetica-Bold")
        text(pdf, 39, 181, "Blue: convection in a fluid", 16, "#7892cb", "Helvetica-Bold")
        text(pdf, 39, 148, "Gray note: compare one variable at a time.", 13, "#b4b4b4")
        block(pdf, 34, 97, 285, 29, "#fff19a")
        text(pdf, 41, 107, "Recall: radiation needs no material medium.", 12, "#272323")
        text(pdf, 39, 66, "复习提示：辐射不需要介质。", 15, INK, "NotoSC")

        block(pdf, 392, 64, 290, 214, "#f1f5fb")
        text(pdf, 407, 251, "Model heat flow", 16, INK, "Helvetica-Bold")
        text(pdf, 407, 233, "Relative units • illustrative values", 10, "#536275")
        bars = [(420, 95, "#e38c72", "65", "Solid"), (491, 69, "#547cc4", "47", "Fluid"),
                (562, 49, "#75b0a1", "34", "Vacuum")]
        for x, height, color, value, label in bars:
            block(pdf, x, 100, 49, height, color)
            text(pdf, x + 8, 107 + height, value, 13, INK, "Helvetica-Bold")
            text(pdf, x, 82, label, 11)
        pdf.setStrokeColor(HexColor("#8c9fb4"))
        pdf.line(409, 100, 647, 100)
        pdf.showPage()

        pdf.setPageSize(SIZES[1])
        block(pdf, 0, 0, 720, 405, "#182539")
        heading(pdf, "Why a thermos works", "保温瓶为什么能保温", *SIZES[1], 2, dark=True)
        text(pdf, 39, 244, "A thermos slows the main routes for heat loss.", 16, "#f7faff")
        text(pdf, 39, 204, "Vacuum gap limits conduction and convection.", 15, "#a7caff")
        text(pdf, 39, 170, "Reflective surfaces reduce radiation.", 15, "#ffcc89")
        text(pdf, 39, 116, "思考：瓶盖打开后，热量如何传递？", 17, "#e0e8f5", "NotoSC")
        for x, color in [(506, "#91b6ec"), (546, "#deab72"), (586, "#cad6e5")]:
            block(pdf, x, 119, 15, 126, color)
        text(pdf, 488, 93, "Wall / gap / inner wall", 12, "#dae6f7")
        pdf.showPage()

        pdf.setPageSize(SIZES[2])
        heading(pdf, "Sketch a cooling curve", "画出冷却曲线", *SIZES[2], 3)
        text(pdf, 39, 438, "Mark the steepest part of the curve.", 16)
        text(pdf, 39, 409, "先标出温度下降最快的一段。", 15, INK, "NotoSC")
        for y in range(130, 363, 44):
            block(pdf, 65, y, 329, 1, "#cad8e9")
        pdf.setStrokeColor(HexColor("#223852"))
        pdf.lines([(65, 130, 65, 355), (65, 130, 394, 130)])
        pdf.setStrokeColor(HexColor("#2b73ae"))
        pdf.setLineWidth(4)
        curve = pdf.beginPath()
        curve.moveTo(65, 335)
        curve.curveTo(125, 201, 238, 155, 390, 148)
        pdf.drawPath(curve)
        text(pdf, 310, 109, "Time", 12)
        text(pdf, 65, 367, "Temperature", 12)
        pdf.showPage()

        pdf.setPageSize(SIZES[3])
        heading(pdf, "Test one variable", "只改变一个变量", *SIZES[3], 4)
        for index, (label, explanation, tone) in enumerate([
            ("Keep constant", "Same cup, same amount of water, same starting temperature.", "#e7eef8"),
            ("Change", "Cover one cup and leave the other cup open.", "#f8ead7"),
            ("Measure", "Record the temperature once a minute for ten minutes.", "#daeee4"),
        ]):
            y = 262 - index * 83
            block(pdf, 38, y, 564, 65, tone)
            text(pdf, 54, y + 40, label, 17, INK, "Helvetica-Bold")
            text(pdf, 54, y + 17, explanation, 14)
        pdf.showPage()

        pdf.setPageSize(SIZES[4])
        heading(pdf, "Quick review", "考前快速复习", *SIZES[4], 5)
        text(pdf, 39, 243, "Which heat paths still work across a vacuum?", 19)
        text(pdf, 39, 189, "What would you hold constant in the cup experiment?", 19)
        text(pdf, 39, 128, "试着用自己的话解释。", 19, INK, "NotoSC")
        pdf.showPage()
        pdf.save()


def comparison(outputs: list[Path], layout: Layout, target: Path) -> None:
    scale = 2.5
    slide_width, slide_height = 510, 287
    inset, gutter, step = 24, 14, 325
    image = Image.new("RGB", (2 * inset + 3 * slide_width + 2 * gutter, 2 * step + 90), "#e9edf3")
    draw = ImageDraw.Draw(image)
    draw.text((inset, 17), "PrintFlow | Heat transfer handout", fill=INK, font=ImageFont.load_default(size=29))
    for column, (path, label) in enumerate(zip(outputs, ("Original color", "Standard grayscale", "Enhanced"), strict=True)):
        x = inset + column * (slide_width + gutter)
        draw.text((x, 57), label, fill=INK, font=ImageFont.load_default(size=20))
        with pdfium.PdfDocument(path) as document:
            page = document[0]
            bitmap = page.render(scale=scale)
            rendered = bitmap.to_pil()
            for index, size in enumerate(SIZES[:2]):
                rect = layout.place(index, *size)
                top = layout.sheet_size[1] - rect.y - rect.height
                box = tuple(round(value * scale) for value in (rect.x, top, rect.x + rect.width, top + rect.height))
                cropped = rendered.crop(box).resize((slide_width, slide_height), Image.Resampling.LANCZOS)
                image.paste(cropped, (x, 90 + index * step))
    image.save(target, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, required=True, help="Noto Sans SC TrueType font")
    parser.add_argument("--source", type=Path, required=True, help="new filename for the demo lecture PDF")
    parser.add_argument("--proof-dir", type=Path, required=True, help="directory for the three A4 handouts")
    parser.add_argument("--comparison", type=Path, required=True, help="PNG comparison filename")
    args = parser.parse_args()
    args.proof_dir.mkdir(parents=True, exist_ok=True)
    args.comparison.parent.mkdir(parents=True, exist_ok=True)
    draw_lecture(args.source, args.font)
    layout = Layout(nup=4, orientation="landscape")
    outputs = []
    for mode in MODES:
        path = args.proof_dir / f"lecture-{mode}.pdf"
        convert_pdf(args.source, path, layout=layout, mode=mode, border=True)
        outputs.append(path)
    comparison(outputs, layout, args.comparison)


if __name__ == "__main__":
    main()
