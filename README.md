# PrintFlow

[简体中文](README.zh-CN.md)

PrintFlow prepares lecture PDFs for black-and-white printing and fits multiple slides onto each A4 sheet. It is built for students printing reference material for an open-book exam, where pale annotations can fade, colors can look alike in gray, and dark slide backgrounds can use a lot of toner. Conversion runs locally on Windows and requires no account or API.

## See the output

![The same two lecture slides in original color, standard grayscale and enhanced grayscale. Pale text becomes darker and the uniform dark slide becomes light.](docs/print-comparison.png)

The comparison uses crops from the first sheet of three actual 4-up landscape exports. On the light slide, enhanced mode darkens the red and blue notes and the pale gray caption while keeping the highlighter light. On the dark slide, it changes the background to white and turns the light text dark. The five-slide [original demo](examples/lecture-demo.pdf) was written for this project and mixes English, Chinese, and three page sizes. The full A4 output is available in [original color](output/pdf/lecture-original.pdf), [standard grayscale](output/pdf/lecture-grayscale.pdf), and [enhanced grayscale](output/pdf/lecture-enhanced.pdf).

## Install on Windows

Use Git, [uv](https://docs.astral.sh/uv/getting-started/installation/), and Python 3.12. If uv needs to install Python, run `uv python install 3.12` first.

```powershell
git clone https://github.com/qxder/PrintFlow.git
cd PrintFlow
uv sync --locked --no-dev --python 3.12
uv run --locked --no-dev printflow --version
```

## Make a handout

```powershell
uv run --locked --no-dev printflow "examples/lecture-demo.pdf" -o "Exam handout.pdf" --nup 4 --mode enhanced --paper a4 --orientation landscape --dpi 300 --border
uv run --locked --no-dev printflow "Lecture notes.pdf" -o "Color handout.pdf" --nup 2 --mode original
uv run --locked --no-dev printflow --help
```

Omitting `-o` saves `<input stem>-printflow.pdf` beside the input. Quote filenames with spaces. PrintFlow reports progress and refuses to overwrite any existing file, including the source. Open the result in your PDF viewer and choose A4, actual size, and one PDF page per sheet. The exported PDF already contains the multiple-slide layout.

| Option | Choices and defaults |
| --- | --- |
| `--mode` | `original` keeps color, vector artwork, and existing selectable text. `grayscale` converts to standard gray. `enhanced` (default) targets pale print details and dominant dark backgrounds. |
| `--nup` | `1` (default), `2`, `4`, `8` pages per sheet. Slides fill left to right, then top to bottom, with their original aspect ratio. Unused cells stay empty. |
| `--paper`, `--orientation` | A4 only. `portrait` (default) or `landscape`. |
| `--margin`, `--gap`, `--border` | Outer margin of `10` mm, gap of `4` mm, and an optional border around the fitted slide. |
| `--dpi` | `150`, `300` (default), or `600` for raster modes, measured at the output's printed size. |
| `--contrast`, `--emphasis` | `0` to `2`, default `1` each. Adjust local contrast and color emphasis in enhanced mode. Dark background detection remains active at zero. |

## How enhanced mode works

PrintFlow estimates the brightness around each pixel. It darkens strokes that are already slightly darker than their surroundings, then applies a smaller adjustment using color saturation and brightness. This can make pale text easier to read while retaining gray levels inside charts and light highlight blocks. When a fairly uniform dark tone covers most of the slide and its perimeter, PrintFlow reverses that slide's light-dark relationship so the background takes less ink.

Raster modes render one slide at a time at its fitted print size and write each grayscale image to disk with lossless compression. The original-color mode places the source PDF drawing commands on each sheet.

## Known limitations

- Grayscale and enhanced output are rasterized. Text search, selection, and copying are unavailable in those exports. Higher DPI can improve rasterization of vector text, but cannot recover details missing from the source image.
- Enhancement uses visual heuristics. Colors with similar gray values can remain hard to distinguish, some photographs and small text may look better in grayscale, and dark panels on otherwise light pages may remain dark.
- PrintFlow exports static page content. Interactive forms, annotations, links, and bookmarks are omitted. Encrypted PDFs require an unlocked copy.
- Large images embedded in a source PDF can take memory to decode. Vector export also retains PDF objects while writing. The incremental raster writer caps individual output PDFs at 10 GB.

## Development and roadmap

```powershell
uv sync --locked
uv run --locked pytest
```

| Path | Purpose |
| --- | --- |
| `src/printflow/` | Command line, PDF input and output, grayscale enhancement, and A4 layout |
| `tests/` | Layout, rendering, CLI, input protection, and memory regression tests |
| `examples/` | Original lecture PDF and sample generator |
| `output/pdf/` | Printable PDFs generated from the original lecture |
| `docs/` | Visual comparison and dependency licensing |
| `.github/workflows/ci.yml` | Python 3.12 tests on Windows and Ubuntu |

The next iteration should test the algorithm on physical black-and-white prints of openly licensed or original slides, especially pale text, dark panels and similar-tone chart colors. Use the findings to tune defaults and decide whether a photo-friendly preset is worthwhile.

To regenerate the examples, download the [Noto Sans SC TrueType font](https://github.com/google/fonts/tree/main/ofl/notosanssc), save it as `NotoSansSC.ttf`, and choose new paths for the generated PDFs.

```powershell
uv sync --locked --group examples
uv run --locked --group examples python examples/make_demo.py --font NotoSansSC.ttf --source "Demo lecture.pdf" --proof-dir "Demo proofs" --comparison "Demo proofs/comparison.png"
```

## License

PrintFlow uses the [MIT License](LICENSE). See [third-party licensing](docs/dependency-licenses.md) for dependencies and the demo's embedded font. Release changes are listed in [CHANGELOG.md](CHANGELOG.md).
