# PrintFlow business requirements and delivery

[English](business-requirements.md) | [简体中文](business-requirements.zh-CN.md)

## Problem and product position

PrintFlow started with the developer's own open-book exam preparation. The course material was already in PDF form, but it took work to turn it into a handout. One slide per sheet used a lot of paper. Packing slides together made small text harder to read. In black and white, colored cues and chart series sometimes looked alike, pale detail faded, and dark backgrounds covered much of the sheet. Configuring the layout by hand made it hard to check the whole result before printing. Some online converters asked for the course file to be uploaded.

The primary user is a university student preparing printed reference material under time pressure. The handoff is an ordinary A4 PDF the student can open locally or send to a print shop of their choice. PrintFlow fits between the source PDF and the print dialog, where it can combine readable monochrome output, compact layout, and a preview of the actual export. The developer's experience establishes the problem. Its prevalence and the magnitude of savings remain open validation questions.

## User workflow and product decisions

1. **Start with a PDF.** Open a local lecture or the bundled project-created sample. Web is the lowest-friction entry point. Windows supports a portable build, while the CLI supports repeatable exports with explicit parameters.
2. **Balance paper and readability.** Set pages per sheet and A4 direction. Automatic orientation compares the fitted layouts, and manual controls let students adjust margins and spacing for the document and printer. Use fewer slides per sheet when labels or notes become too small.
3. **Compare print tones.** Try Original, Grayscale, and Enhanced with the same layout. For color-coded charts, compare the rendered output against the source before choosing a mode.
4. **Check and hand off.** Review the first and final sheets, export a PDF, and print at actual size with one exported PDF page per side. The student can share that output directly with a printer or print shop.

The current scope is PDF-to-A4 preparation. The workflow assumes that the student has a PDF they are permitted to print and can choose a printer. Physical print quality depends on the source, paper, and printer, and should be assessed separately from digital export quality.

## Requirements and acceptance

The IDs below link each requirement to behavior that can be reviewed or tested. The checks describe how to verify a release candidate.

| ID | User need | Product response | Acceptance check |
| --- | --- | --- | --- |
| R1 | Carry fewer sheets and keep slide order | Fit 1, 2, 4, or 8 slides on an A4 page, preserving aspect ratio | For the original five-slide fixture at four-up, independently read the output as two A4 pages. The first holds slides 1–4 in order and the second holds slide 5. |
| R2 | Read pale text and distinguish colored cues on a monochrome handout | Offer standard grayscale and enhanced contrast and color emphasis alongside Original | Compare pale strokes and chart fills in the same layout. Shared tone fixtures cover representative cases. Check mixed-color charts and fine text on physical prints before drawing broader conclusions. |
| R3 | Reduce dark background coverage | Lighten predominantly uniform dark slides in Enhanced mode | Compare the dark-slide region in the sample grayscale and enhanced exports. The latter should have a lighter background with legible foreground. Record actual toner use only from a controlled print comparison. |
| R4 | Spend less time setting up print layout | Provide automatic orientation, manual overrides, A4 margins, spacing, and borders | Switch between portrait, landscape, and auto with tall and wide sample pages. Check fitted content lies within the configured area and keeps its proportions. |
| R5 | See the result before committing to print | Render the selected layout in the preview with an original-vs-processed comparison | Change a layout setting and confirm the preview updates. Compare the final sheet with the exported PDF. Review wide and narrow web layouts and the Windows preview. |
| R6 | Keep course files on the processing device | Process PDFs in the browser worker or the local Windows/CLI pipeline | Inspect HTTP requests during import, preview, and export. The browser test expects only same-origin static GET requests without a document payload. |
| R7 | Recover from common errors and understand the interface | Localize the web and desktop controls, help, and errors. Protect existing files in the Windows and CLI export workflow. | Try damaged and encrypted PDFs, cancel an export, and switch languages with a preview open. Verify the preference persists after reopening. For Windows or CLI, test an existing output path and confirm the original content remains intact. |

### Evidence and remaining questions

- **Available evidence** · The project-created [lecture PDF](../examples/lecture-demo.pdf), [rendered comparison](print-comparison-v02.png), and [export regressions](../tests/test_pipeline.py) cover digital behavior for a known input. Reproducible [layout and tone fixtures](../tests/fixtures/print-rules.json) compare rule behavior across Python and TypeScript. The screenshots show [Web](web-print-preview.png), [narrow Web](web-mobile-preview.png), and [Windows](desktop-print-preview.png) views.
- **Paper use** · Count the exported PDF pages under the same print settings. The five-slide sample yields two A4 pages with four-up, compared with five A4 pages at one-up. This is a layout result for that fixture.
- **Readability and toner** · Compare grayscale and enhanced output at the same A4 scale, printer, resolution, and print settings. Record whether pale labels, chart series, and notes can be distinguished. If toner measurement is available, record the method and conditions alongside the result.
- **Workflow effort** · To validate the intended time savings, time the same task from PDF selection to a print-ready file using a standard print-dialog workflow and PrintFlow. Record the setting changes and reasons for reprints. User research and quantified time savings remain to be validated.

## Technical solution

```mermaid
flowchart LR
    Input["Local PDF"] --> Validate["Read PDF and validate settings"]
    Validate --> Layout["Fit slides to the A4 grid"]
    Layout --> Process["Keep original content or apply gray tones"]
    Process --> Preview["Render selected sheet for preview"]
    Process --> Export["Write or download the A4 PDF"]
```

| Decision | Rationale and trade-off |
| --- | --- |
| Static web app and local Windows/CLI processing | A print dialog is convenient for basic multi-up layout. PrintFlow adds tone comparison and preserves a reusable PDF while keeping document processing on the device. Static hosting serves app assets. Browser memory and runtime APIs limit some larger jobs. |
| Preview from the export path | The preview uses the same settings and export engine in its own interface. Reviewing an exported sheet validates layout and tones without consuming paper. A physical printer adds separate drivers, scaling, and toner behavior. |
| Preserve color in Original and rasterize Grayscale/Enhanced | Original can retain selectable PDF text. Raster processing lets the enhanced mode adjust local contrast, gray values, and uniform dark backgrounds. The resulting raster pages lose selectable text, and some nearly equal tones remain hard to distinguish. |
| Fit A4 layouts by content size | Auto compares landscape and portrait across the input and weighs relative fitted page size and content area. Manual direction and page count keep the student in control when dense slides need more space. |
| Shared rules across two runtimes | The web app uses PDF.js, pdf-lib, and TypeScript in a worker. Windows and CLI reuse Python, PDFium, and pypdf. Shared fixtures help keep layout and tonal behavior aligned. Font rasterization, antialiasing, and color handling can differ by renderer. |

The web app caps input at 128 MiB and compressed output at 384 MiB. The Windows/CLI raster pipeline writes sequentially to disk and can handle larger outputs, subject to the document and machine. Exports are static PDF pages. Use an unlocked copy for protected material. [User guide and troubleshooting](user-guide.md)

## Delivery workflow

1. **Define the change.** Describe the user problem, the affected requirement IDs, expected behavior, and any new limits in the pull request. For changes to layout or enhancement, select a project-created or open-licensed fixture and document the expected change.
2. **Verify locally.** Run Python and web checks. Compare the sample preview and export, check the final sheet with a PDF reader, and review the relevant messages or settings in both English and Simplified Chinese.
3. **Review CI before merge.** The CI workflow runs Python checks on Windows and Ubuntu, and web unit, build, and browser checks on Ubuntu. Review affected screenshots and docs together with the test results. [CI workflow](../.github/workflows/ci.yml)
4. **Deliver the selected entry points.** When GitHub Pages is configured, the Pages workflow builds and deploys `web/dist/` from `main`. Build the Windows x64 portable ZIP separately from the approved revision. Extract the full ZIP in a fresh directory and run the documented check before attaching it to a release. [Pages workflow](../.github/workflows/pages.yml) · [Windows build and smoke check](desktop-packaging.md)
5. **Verify delivery and record limitations.** Open the deployed path and run sample import, preview, and export. Confirm the release archive, third-party notices, and version match the release notes. Record the tested browser and Windows environment. Windows signing and testing on additional Windows environments are separate release considerations. [Live app](https://qxder.github.io/PrintFlow/) · [Releases](https://github.com/qxder/PrintFlow/releases) · [Changelog](../CHANGELOG.md)
6. **Handle regressions.** Reproduce the issue with a shareable fixture and record expected versus actual output. If the web deployment regresses, revert to a known working revision through `main` and verify the resulting Pages build. For Windows, document the affected version and validate a corrected archive before sharing it.

### Local verification commands

From the repository root, run Python checks with Python 3.12 and uv.

```powershell
uv sync --locked --python 3.12
uv run --locked pytest
```

From the repository root, run web checks with Node.js 24 LTS.

```powershell
cd web
npm ci
npm test
npm run build
npx playwright install chromium
npm run test:browser
```

For demo regeneration, obtain the [Noto Sans SC TrueType font](https://github.com/google/fonts/tree/main/ofl/notosanssc) and save it as `NotoSansSC.ttf`. From the repository root, generate three sample exports in a new directory.

```powershell
uv sync --locked --group examples
uv run --locked --group examples python examples/make_demo.py --font NotoSansSC.ttf --source "Demo lecture.pdf" --proof-dir "Demo proofs" --comparison "Demo proofs/comparison.png"
```

The existing [original](../output/pdf/lecture-original.pdf), [grayscale](../output/pdf/lecture-grayscale.pdf), and [enhanced](../output/pdf/lecture-enhanced.pdf) example exports are available for review.
