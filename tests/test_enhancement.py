from PIL import Image, ImageDraw

from printflow.enhancement import enhance


def test_enhancement_darkens_light_strokes_and_retains_chart_tones():
    slide = Image.new("RGB", (360, 200), "white")
    draw = ImageDraw.Draw(slide)
    draw.line((18, 20, 120, 20), fill="#d28c8c", width=4)
    draw.line((18, 40, 120, 40), fill="#999fcd", width=4)
    draw.line((18, 60, 120, 60), fill="#bdbdbd", width=4)
    draw.line((18, 80, 120, 80), fill="black", width=4)
    draw.rectangle((16, 100, 130, 120), fill="#fff49b")
    draw.rectangle((160, 25, 205, 170), fill="#ee9977")
    draw.rectangle((225, 65, 270, 170), fill="#4d78cb")
    gray = slide.convert("L")
    result = enhance(slide, 300, 1, 1)
    assert result.mode == "L"
    assert result.getpixel((0, 0)) == 255
    for y in (20, 40, 60):
        assert result.getpixel((40, y)) < gray.getpixel((40, y)) - 20
    assert result.getpixel((40, 80)) == 0
    assert result.getpixel((40, 110)) >= 225
    bar_tones = [result.getpixel((x, 120)) for x in (184, 248)]
    assert min(bar_tones) > 65 and abs(bar_tones[0] - bar_tones[1]) > 25
    assert enhance(slide, 300, 0, 0).tobytes() == gray.tobytes()
    assert enhance(slide, 300, 1, 2).getpixel((40, 20)) < result.getpixel((40, 20))
    assert enhance(slide, 300, 2, 1).getpixel((40, 60)) < result.getpixel((40, 60))


def test_uniform_dark_slide_lightens_and_white_text_becomes_dark():
    slide = Image.new("RGB", (360, 200), "#17223a")
    draw = ImageDraw.Draw(slide)
    draw.line((18, 20, 120, 20), fill="white", width=4)
    result = enhance(slide, 300, 1, 1)
    assert result.getpixel((0, 0)) > 245
    assert result.getpixel((40, 20)) == 0

    # A broad dark panel on a white page does not trigger whole-page inversion.
    ImageDraw.Draw(slide).rectangle((0, 125, 359, 199), fill="white")
    result = enhance(slide, 300, 1, 1)
    assert result.getpixel((180, 80)) < 65
    assert result.getpixel((180, 180)) == 255
