# PrintFlow

[English](README.md) | [简体中文](README.zh-CN.md)

[Try online](https://qxder.github.io/PrintFlow/) · [Download for Windows](https://github.com/qxder/PrintFlow/releases) · [User guide](docs/user-guide.md)

PrintFlow prepares lecture PDFs for black-and-white printing and fits multiple slides onto each A4 sheet. It is built for students printing reference material for an open-book exam. Use PrintFlow in a browser, as a Windows desktop app, or from the command line. All three process documents locally and work without accounts or paid services. The web and desktop apps follow the browser or Windows display language on first use. Choose **English** or **简体中文** in the toolbar to switch immediately and save your preference. In-app help follows the same choice.

## PrintFlow Web

![PrintFlow Web showing original and enhanced previews of a four-up A4 sheet](docs/web-print-preview.png)

Drop a PDF or choose the sample lecture. Choose the processing mode, pages per sheet, and paper direction. The side-by-side preview renders your actual settings. Use the sheet controls to check the handout, then choose **Download PDF**. On smaller screens the previews [stack vertically](docs/web-mobile-preview.png).

To run the web app locally, use Node.js 24 LTS.

```powershell
cd web
npm ci
npm run dev
```

Open `http://localhost:5173/PrintFlow/`. To test the static production site, run `npm run build` and `npm run preview`, then open `http://localhost:4173/PrintFlow/`. The build output is `web/dist/`. The [Pages workflow](.github/workflows/pages.yml) targets [the GitHub Pages project URL](https://qxder.github.io/PrintFlow/) when Pages is enabled with GitHub Actions as the source. The local production preview works before deployment.

## Windows desktop app

![Windows desktop PrintFlow in Chinese on a 150 percent display, previewing an enhanced A4 handout](docs/desktop-print-preview.png)

Extract the complete portable ZIP and run `PrintFlow.exe` inside the `PrintFlow` folder. Keep the `_internal` and `licenses` folders beside it. The Windows x64 build runs without Python, uv, Git, or administrator privileges. Import a PDF, configure the layout, choose an output path, and select **Export PDF**. The app remembers print settings and recent files on your device and lets you switch language and theme.

Launch from a source checkout or build the portable ZIP with Python 3.12 and uv.

```powershell
uv sync --locked --extra desktop
uv run --locked --extra desktop printflow-gui

uv sync --locked --extra desktop --group bundle
uv run --locked --extra desktop --group bundle python packaging/build_windows.py
```

The build writes `artifacts/PrintFlow/PrintFlow.exe` and `artifacts/PrintFlow-0.2.0-windows-x64.zip` on x64 Windows. See the [desktop build and verification notes](docs/desktop-packaging.md).

## See the output

![Original color, grayscale, and enhanced slides from actual Windows and browser exports](docs/print-comparison-v02.png)

The comparison uses crops from A4 exports of the five-slide [original lecture](examples/lecture-demo.pdf). Enhanced mode deepens pale notes and shifts a uniform dark slide to a light background. Windows and the web use the same enhancement and A4 layout rules. Their renderers can produce small differences in fonts, antialiasing, and color conversion. The original v0.1.0 exports remain available in [color](output/pdf/lecture-original.pdf), [grayscale](output/pdf/lecture-grayscale.pdf), and [enhanced grayscale](output/pdf/lecture-enhanced.pdf).

## CLI on Windows

Use Git, [uv](https://docs.astral.sh/uv/getting-started/installation/), and Python 3.12. If uv needs to install Python, run `uv python install 3.12` first.

```powershell
git clone https://github.com/qxder/PrintFlow.git
cd PrintFlow
uv sync --locked --no-dev --python 3.12
uv run --locked --no-dev printflow --version
```

### Make a handout

```powershell
uv run --locked --no-dev printflow "examples/lecture-demo.pdf" -o "Exam handout.pdf" --nup 4 --mode enhanced --paper a4 --orientation auto --dpi 300 --border
uv run --locked --no-dev printflow "Lecture notes.pdf" -o "Color handout.pdf" --nup 2 --mode original
uv run --locked --no-dev printflow --help
```

Omitting `-o` saves `<input stem>-printflow.pdf` beside the input. Quote filenames with spaces. PrintFlow reports progress and refuses to overwrite any existing file, including the source. Open the result in your PDF viewer and choose A4, actual size, and one PDF page per sheet. The exported PDF already contains the multiple-slide layout.

| Option | Choices and defaults |
| --- | --- |
| `--mode` | `original` keeps color, vector artwork, and existing selectable text. `grayscale` converts to standard gray. `enhanced` (default) targets pale print details and dominant dark backgrounds. |
| `--nup` | `1` (default), `2`, `4`, `8` pages per sheet. Slides fill left to right, then top to bottom, with their original aspect ratio. Unused cells stay empty. |
| `--paper`, `--orientation` | A4. The CLI defaults to `portrait` and also accepts `landscape` and `auto`. Web and desktop default to auto. |
| `--margin`, `--gap`, `--border` | Outer margin of `10` mm, gap of `4` mm, and an optional border around the fitted slide. |
| `--dpi` | `150`, `300` (default), or `600` for raster modes, measured at the output's printed size. |
| `--contrast`, `--emphasis` | `0` to `2`, default `1` each. Adjust local contrast and color emphasis in enhanced mode. Dark background detection remains active at zero. |

## How enhanced mode works

PrintFlow estimates the brightness around each pixel. It darkens strokes that are already slightly darker than their surroundings, then applies a smaller adjustment using color saturation and brightness. This can make pale text easier to read while retaining gray levels inside charts and light highlight blocks. When a fairly uniform dark tone covers most of the slide and its perimeter, PrintFlow reverses that slide's light-dark relationship so the background takes less ink.

The algorithm gives some similarly bright warm and cool chart colors distinct gray values. Auto orientation compares the two A4 layouts for all pages, weighting the relative size of each fitted page before total filled area. Both apps preview a sheet produced by their export engine and render sequentially in the background. The browser uses PDF.js, pdf-lib and TypeScript in a Worker. The Windows GUI and CLI use the Python engine with PDFium and pypdf.

## Known limitations

- Grayscale and enhanced output are rasterized. Text search, selection, and copying are unavailable in those exports. Higher DPI can improve rasterization of vector text, but cannot recover details missing from the source image.
- Enhancement uses visual heuristics. Colors with similar gray values can remain hard to distinguish, some photographs and small text may look better in grayscale, and dark panels on otherwise light pages may remain dark.
- PrintFlow exports static page content. Interactive forms, annotations, links, and bookmarks are omitted. Encrypted PDFs require an unlocked copy.
- The browser requires Web Workers, OffscreenCanvas and CompressionStream. Edge was used for the local acceptance run. Web input is capped at 128 MiB and compressed output at 384 MiB. A 600 DPI export can reach device limits even below those caps. The desktop raster writer writes directly to disk and supports larger output.
- Documents with uncommon PDF graphics, fonts or rendering features may differ between the remapped output and the source.

## Development and roadmap

```powershell
uv sync --locked
uv run --locked pytest
cd web
npm ci
npm test
npm run build
npx playwright install chromium
npm run test:browser
```

| Path | Purpose |
| --- | --- |
| `web/` | Browser app, Worker, static build, and browser tests |
| `src/printflow/` | Desktop UI, command line, PDF pipeline, layout, and enhancement |
| `tests/` | Python regression tests and shared layout and tone fixtures |
| `packaging/` | Windows portable build and notices |
| `examples/` | Original lecture PDF and sample generator |
| `output/pdf/` | Printable PDFs generated from the original lecture |
| `docs/` | Visual comparison and dependency licensing |
| `.github/workflows/` | Python and web CI and GitHub Pages deployment |

The next iteration should test the algorithm on physical black-and-white prints of openly licensed or original slides, especially pale text, dark panels and similar-tone chart colors. Use the findings to tune defaults and decide whether a photo-friendly preset is worthwhile.

To regenerate the examples, download the [Noto Sans SC TrueType font](https://github.com/google/fonts/tree/main/ofl/notosanssc), save it as `NotoSansSC.ttf`, and choose new paths for the generated PDFs.

```powershell
uv sync --locked --group examples
uv run --locked --group examples python examples/make_demo.py --font NotoSansSC.ttf --source "Demo lecture.pdf" --proof-dir "Demo proofs" --comparison "Demo proofs/comparison.png"
```

## License

PrintFlow uses the [MIT License](LICENSE). See [third-party licensing](docs/dependency-licenses.md) for dependencies and the demo's embedded font. Release changes are listed in [CHANGELOG.md](CHANGELOG.md).
