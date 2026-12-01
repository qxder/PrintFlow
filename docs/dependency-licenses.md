# Third-party licensing

[English](dependency-licenses.md) | [简体中文](dependency-licenses.zh-CN.md)

PrintFlow is MIT-licensed. `uv` installs dependencies separately and retains the notices in their distributions. PrintFlow's source tree does not redistribute the dependency wheels or binary libraries.

| Dependency | Use | Upstream license |
| --- | --- | --- |
| pypdf | Vector PDF layout | [BSD-3-Clause](https://github.com/py-pdf/pypdf/blob/main/LICENSE) |
| pypdfium2 | PDF rendering | [Apache-2.0 or BSD-3-Clause, plus PDFium and bundled dependency notices](https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing) |
| Pillow | Image processing | [MIT-CMU](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| NumPy | Numerical operations | [BSD-3-Clause, plus bundled component notices](https://numpy.org/doc/stable/license.html) |
| pytest | Tests | [MIT](https://github.com/pytest-dev/pytest/blob/main/LICENSE) |
| ReportLab | Example generation | [BSD](https://pypi.org/project/reportlab/) |

These direct dependency licenses permit use by the MIT-licensed PrintFlow project. A distribution that bundles the dependency binaries would also need to carry the terms and notices for the included builds, particularly PDFium and NumPy. Review the license files shipped with the wheels for the target platform.

The Windows portable package bundles the Python and Tcl/Tk runtimes, TkinterDnD2 and TkDnD, PyInstaller's bootloader, and the core dependencies. It includes applicable notices in `licenses/`. [Python](https://docs.python.org/3/license.html) · [TkinterDnD2](https://pypi.org/project/tkinterdnd2/) · [TkDnD](https://github.com/petasis/tkdnd/blob/master/license.terms) · [PyInstaller](https://pyinstaller.org/en/stable/license.html)

The web build includes React (MIT), PDF.js (Apache-2.0) and pdf-lib (MIT). Bundled package notices are collected in `web/dist/pdf-assets/THIRD-PARTY.txt`. Notices distributed alongside PDF.js CMaps, fonts and WASM assets remain in their respective directories. [React](https://github.com/facebook/react/blob/main/LICENSE) · [PDF.js](https://github.com/mozilla/pdf.js/blob/master/LICENSE) · [pdf-lib](https://github.com/Hopding/pdf-lib/blob/master/LICENSE.md)

The lecture text, layout, and charts were created for PrintFlow. The lecture PDF and original-color handout embed subsets of Noto Sans SC for Chinese text. The font uses [SIL Open Font License 1.1](https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt). The complete font is downloaded separately only when regenerating the examples.
