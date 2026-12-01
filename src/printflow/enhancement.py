"""Luminance and local-contrast heuristics for printed lecture slides."""

import numpy as np
from PIL import Image, ImageFilter


def _dark_background(gray: Image.Image) -> float | None:
    sample = np.asarray(gray.resize((96, 96), Image.Resampling.BOX), dtype=np.float32)
    edge = np.concatenate((sample[0], sample[-1], sample[1:-1, 0], sample[1:-1, -1]))
    background = float(np.median(edge))
    # Require a dark, fairly uniform color at both the perimeter and across most of the slide.
    if (background < 100 and np.mean(np.abs(edge - background) < 18) > 0.85
            and np.mean(np.abs(sample - background) < 22) > 0.65):
        return background
    return None


def enhance(rgb: Image.Image, dpi: int, contrast: float, emphasis: float) -> Image.Image:
    """Return an 8-bit grayscale image, using bounded work arrays for each strip."""
    gray = rgb.convert("L")
    dark = _dark_background(gray)
    if dark is not None:
        gray = gray.point([round(min(255, (255 - value) * 255 / (255 - dark)))
                           for value in range(256)])
    if contrast == 0 and emphasis == 0:
        return gray

    radius = max(2, dpi / 25.4 * 0.85)
    local = gray.filter(ImageFilter.BoxBlur(radius))
    width, height = gray.size

    for top in range(0, height, 96):
        box = (0, top, width, min(top + 96, height))
        tone = np.asarray(gray.crop(box), dtype=np.float32) / 255
        nearby = np.asarray(local.crop(box), dtype=np.float32) / 255
        darker = np.maximum(nearby - tone, 0)
        # Boost light strokes on a lighter neighborhood, and reduce the effect on near-white noise.
        local_gain = darker * tone * np.clip((darker - 0.012) / 0.065, 0, 1)

        pixels = np.asarray(rgb.crop(box))[:, :, :3].astype(np.float32) / 255
        peak = pixels.max(axis=2)
        chroma = peak - pixels.min(axis=2)
        saturation = chroma / np.maximum(peak, 1 / 255)
        color = np.sqrt(saturation * chroma)
        # Favor colored foreground strokes over large fills and preserve bright highlighter washes.
        foreground = np.clip(darker / 0.18, 0, 1)
        headroom = np.clip((0.98 - tone) / 0.42, 0, 1)
        hue = (pixels[:, :, 0] - pixels[:, :, 2]) / np.maximum(chroma, 1 / 255)
        # A small warm/cool bias in smoother regions helps some equal-luminance series separate.
        accent_gain = color * headroom * tone * (
            0.19 * (0.25 + 0.75 * foreground) + 0.11 * hue * (1 - foreground)
        )

        adjusted = tone - contrast * 1.35 * local_gain - emphasis * accent_gain
        strip = Image.fromarray(np.rint(np.clip(adjusted, 0, 1) * 255).astype(np.uint8))
        gray.paste(strip, (0, top))
    return gray
