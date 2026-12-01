"""Generate the desktop and EXE icon using the PrintFlow mark."""

from PIL import Image, ImageDraw


def printflow_icon(size: int = 256) -> Image.Image:
    image = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 255, 255), radius=60, fill="#087e75")
    draw.polygon([(112, 56), (172, 56), (208, 92), (208, 200), (112, 200)], fill="#bce9e0")
    draw.polygon([(68, 44), (124, 44), (160, 80), (160, 192), (68, 192)], fill="white")
    draw.line([(124, 44), (124, 80), (160, 80)], width=11, fill="#087e75", joint="curve")
    for y, end in ((104, 134), (128, 134), (152, 120)):
        draw.rounded_rectangle((85, y - 5, end, y + 5), radius=5, fill="#087e75")
    return image.resize((size, size), Image.Resampling.LANCZOS)
