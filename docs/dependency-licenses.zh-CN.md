# 第三方许可

[English](dependency-licenses.md) | [简体中文](dependency-licenses.zh-CN.md)

PrintFlow 使用 MIT 许可证。`uv` 单独安装依赖并保留依赖发行包中的声明。PrintFlow 源码不附带这些发行包或二进制库。

| 依赖 | 用途 | 上游许可 |
| --- | --- | --- |
| pypdf | 矢量 PDF 排版 | [BSD-3-Clause](https://github.com/py-pdf/pypdf/blob/main/LICENSE) |
| pypdfium2 | PDF 渲染 | [Apache-2.0 或 BSD-3-Clause，以及 PDFium 和随包依赖的声明](https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing) |
| Pillow | 图像处理 | [MIT-CMU](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| NumPy | 数值运算 | [BSD-3-Clause，以及随包组件的声明](https://numpy.org/doc/stable/license.html) |
| pytest | 测试 | [MIT](https://github.com/pytest-dev/pytest/blob/main/LICENSE) |
| ReportLab | 生成样例 | [BSD](https://pypi.org/project/reportlab/) |

这些直接依赖的许可允许采用 MIT 许可证的 PrintFlow 使用它们。包含依赖二进制文件的发行包还须携带对应构建的许可条款及声明，尤其是 PDFium 和 NumPy。请查阅目标平台依赖发行包中的许可证文件。

Windows 便携包包含 Python 和 Tcl/Tk 运行时、TkinterDnD2、TkDnD、PyInstaller 引导程序及核心依赖。适用的声明位于 `licenses/`。[Python](https://docs.python.org/3/license.html) · [TkinterDnD2](https://pypi.org/project/tkinterdnd2/) · [TkDnD](https://github.com/petasis/tkdnd/blob/master/license.terms) · [PyInstaller](https://pyinstaller.org/en/stable/license.html)

Web 构建包含 React（MIT）、PDF.js（Apache-2.0）和 pdf-lib（MIT）。依赖包声明汇总在 `web/dist/pdf-assets/THIRD-PARTY.txt`。PDF.js 的 CMap、字体和 WASM 资源所附的声明保留在对应目录。[React](https://github.com/facebook/react/blob/main/LICENSE) · [PDF.js](https://github.com/mozilla/pdf.js/blob/master/LICENSE) · [pdf-lib](https://github.com/Hopding/pdf-lib/blob/master/LICENSE.md)

样例课件的文字、排版和图表由 PrintFlow 项目原创。课件 PDF 和原色讲义嵌入了用于显示中文的 Noto Sans SC 字体子集。该字体使用 [SIL Open Font License 1.1](https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt)。仅在重新生成样例时需要另行下载完整字体。
