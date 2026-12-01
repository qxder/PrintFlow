# PrintFlow

[English](README.md) | [简体中文](README.zh-CN.md)

[Try online](https://qxder.github.io/PrintFlow/) · [Windows releases](https://github.com/qxder/PrintFlow/releases) · [User guide](docs/user-guide.md) · [Business requirements and delivery](docs/business-requirements.md)

PrintFlow turns lecture PDFs into A4 handouts for open-book exams. It combines black-and-white enhancement, several slides per sheet, and a preview of the finished layout in one workflow. The web app, Windows app, and command line all process documents on your device.

## Why PrintFlow exists

PrintFlow grew out of the developer's own open-book exam preparation. Lecture decks ran to many pages, and printing one slide per sheet used a lot of paper. Colored highlights, pale text, and some charts became harder to read in black and white, while dark slide backgrounds used more toner. Adjusting pages per sheet, orientation, and margins by hand took time, and it was difficult to compare the finished result. Some online converters also required uploading course material.

The goal is to let students check a handout before printing, fitting it onto fewer sheets while leaving enough room for small text. This firsthand experience is the basis for the [business requirements and validation plan](docs/business-requirements.md).

## From lecture slides to a handout

1. Open a local PDF or load the original five-slide sample in the web app.
2. Choose **Original** to retain color and existing selectable text, **Grayscale** for standard gray, or **Enhanced** for pale detail and broadly uniform dark backgrounds.
3. Fit **1, 2, 4, or 8** slides onto each A4 page. Choose automatic or manual orientation and adjust margins, spacing, and borders.
4. Inspect the preview, including the last page. Export the PDF, then print on A4 at actual size with one PDF page per sheet. PrintFlow has already arranged the slides.

The web app compares original and processed previews side by side on wide screens. Windows uses an **Original** toggle. Both interfaces switch between English and Simplified Chinese and remember the selection.

![The same lecture slides in original color, standard grayscale, and enhanced mode on Windows and the web](docs/print-comparison-v02.png)

The comparison uses actual PDF exports. In the example, four-up layout places five slides on two A4 PDF pages, with only the final slide on the second page. The comparison illustrates on-screen output. Toner savings and small-text legibility still need physical print testing. [Original lecture](examples/lecture-demo.pdf) · [Web preview](docs/web-print-preview.png) · [Windows preview](docs/desktop-print-preview.png) · [Narrow-screen preview](docs/web-mobile-preview.png)

## Getting started

| Entry point | How to use it |
| --- | --- |
| Web | Open the online app in a supported browser and load a local PDF. [Open PrintFlow Web](https://qxder.github.io/PrintFlow/) |
| Windows | Extract the complete x64 portable ZIP and open `PrintFlow.exe` with its accompanying folders. If a ZIP is unavailable in Releases, build it from the source checkout. [Releases](https://github.com/qxder/PrintFlow/releases) · [Windows packaging](docs/desktop-packaging.md) |
| CLI | Use Python 3.12 and uv to convert PDFs with repeatable parameters. [Run from source](#run-from-source) |

### Run from source

Use Node.js 24 LTS. From the repository root, start the web app, then open `http://localhost:5173/PrintFlow/`. To check a production build, run `npm run build` and `npm run preview`, then open `http://localhost:4173/PrintFlow/`.

```powershell
cd web
npm ci
npm run dev
```

To run the Windows app from the repository root, use Python 3.12 and uv.

```powershell
uv sync --locked --extra desktop --python 3.12
uv run --locked --extra desktop printflow-gui
```

Or export the sample from the command line.

```powershell
uv sync --locked --no-dev --python 3.12
uv run --locked --no-dev printflow "examples/lecture-demo.pdf" -o "Exam handout.pdf" --nup 4 --mode enhanced --paper a4 --orientation auto --dpi 300 --border
uv run --locked --no-dev printflow --help
```

The CLI defaults to one page per sheet and portrait orientation. Omitting `-o` writes a new file beside the input with the suffix `-printflow.pdf`. It protects existing files from being overwritten. [Print settings](docs/user-guide.md)

## Technical design

The web app uses PDF.js, pdf-lib, and a TypeScript worker. The desktop app and CLI share a Python pipeline using PDFium and pypdf. Preview and export use the same layout and processing logic within each interface. Shared layout and tone fixtures check both implementations. PDF renderers can differ in font rendering, antialiasing, and color conversion. [Technical solution and trade-offs](docs/business-requirements.md#technical-solution)

Grayscale and enhanced exports are rasterized. Similar colors may remain hard to distinguish, and higher DPI cannot restore detail missing from the source. Exports contain static page content, and encrypted PDFs require an unlocked copy. Web processing caps input at 128 MiB and compressed output at 384 MiB. Some devices can reach their own limits sooner. [Troubleshooting](docs/user-guide.md#troubleshooting)

## Project delivery

Each requirement has an observable acceptance check. GitHub Actions run Python and web checks and publish the static web build from `main` when Pages is configured. The Windows portable ZIP has a separate build and smoke-test procedure. [Acceptance and release workflow](docs/business-requirements.md#delivery-workflow) · [CI](.github/workflows/ci.yml) · [Pages workflow](.github/workflows/pages.yml) · [Changelog](CHANGELOG.md)

| Path | Purpose |
| --- | --- |
| [`web/`](web/) | Browser interface, PDF worker, static build, and browser tests |
| [`src/printflow/`](src/printflow/) | Windows interface, CLI, PDF pipeline, layout, and enhancement |
| [`tests/`](tests/) | Python regression tests and shared layout and tone fixtures |
| [`examples/`](examples/) and [`output/pdf/`](output/pdf/) | Original lecture, PDF samples, and sample generator |
| [`packaging/`](packaging/) and [`docs/`](docs/) | Portable build, requirements, guides, and project evidence |

PrintFlow is distributed under the [MIT License](LICENSE). [Third-party licensing](docs/dependency-licenses.md)
