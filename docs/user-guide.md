# PrintFlow user guide

[English](user-guide.md) | [简体中文](user-guide.zh-CN.md)

## Open PrintFlow

- **Web** · Open PrintFlow and drop a PDF into the file area, choose a file, or load the sample lecture. [Open PrintFlow Web](https://qxder.github.io/PrintFlow/)
- **Windows** · Extract the whole ZIP, then open `PrintFlow.exe`. Choose or drop a PDF. The **Recent files** menu reopens documents already on your device. [Windows downloads](https://github.com/qxder/PrintFlow/releases) · [Local build instructions](desktop-packaging.md)

Select **English** or **简体中文** from the language menu. Switching language keeps the open document and print settings. Without a saved preference, PrintFlow uses the browser's preferred supported language or the Windows display language. It defaults to English when those settings match neither supported language. Select **Help** for a quick start within either app. Standard controls in the Windows file picker follow the system language.

## Choose settings

| Setting | What it does |
| --- | --- |
| Original | Keeps color and, where the source supports it, selectable text. |
| Grayscale | Converts the page to standard black-and-white shades. |
| Enhanced | Increases the contrast of pale marks and lightens fairly uniform dark backgrounds. |
| Pages per sheet | Fits 1, 2, 4, or 8 source pages on each A4 sheet. |
| A4 orientation | Select portrait or landscape. Auto compares both layouts for the current PDF. |
| Output resolution | Choose 150, 300, or 600 DPI for grayscale and enhanced output. |
| Margins, gaps, and borders | Adjust outer margins and space between pages. Add outlines if they help separate slides. |
| Contrast and color emphasis | Adjust the strength of enhanced processing. Compare with the original when colors distinguish chart series. |

## Preview and print

Use the sheet controls to inspect the first and last sheets. The browser compares the original and processed previews side by side on wider screens. On Windows, toggle **Original** to compare. Use fit or zoom to inspect small text.

Choose **Download PDF** on the web or pick a new destination and choose **Export PDF** on Windows. You can cancel processing in progress. Open the finished document and print on A4 at actual size with one PDF page per sheet. PrintFlow already laid out the source pages.

## Troubleshooting

- **Encrypted or damaged PDF** · Try an unlocked copy or export the document again from its source application.
- **No room on the sheet** · Reduce the margin or gap, or fit fewer pages per sheet.
- **Browser runs out of memory** · Lower the DPI, split the file, or use the Windows app. Browser input is capped at 128 MiB and compressed output at 384 MiB.
- **Output already exists** · Save to a new filename. The Windows app protects existing files from being overwritten.
- **Text selection is unavailable** · Grayscale and enhanced output are image-based. Use Original to preserve selectable text where possible.

For command-line examples and local development commands, see the [English README](../README.md).

Translators can find the Web catalogs in [web/src/i18n](../web/src/i18n) and the desktop catalogs in [src/printflow/locales](../src/printflow/locales). Keep the same message keys in each language. The automated tests check catalog coverage.
