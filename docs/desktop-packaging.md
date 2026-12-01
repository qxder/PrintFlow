# Windows desktop build

[English](desktop-packaging.md) | [简体中文](desktop-packaging.zh-CN.md)

The interface uses Python's standard Tkinter and themed ttk widgets. Tk ships with the Windows Python build and can share the existing PDF engine in one small portable application. TkinterDnD2 adds native PDF drag-and-drop. PySide6 offers richer widgets, styling, printing APIs and accessibility out of the box. It also brings Qt binaries and plugins, and redistribution under its community license requires complying with Qt's LGPLv3 or GPLv3 terms. PrintFlow needs only a print settings pane and an image preview, so it uses Tkinter/ttk. [Tkinter documentation](https://docs.python.org/3/library/tkinter.html) · [Qt for Python licensing](https://doc.qt.io/qtforpython-6/commercial/index.html)

PyInstaller builds a portable folder with the runtime, Tcl/Tk, TkDnD, PDFium and the Python libraries. An onedir build avoids single-file unpacking at startup and makes the third-party notices easy to find. The manifest requests the current user's privileges and declares per-monitor DPI awareness. [PyInstaller documentation](https://pyinstaller.org/en/stable/) · [TkinterDnD2 packaging](https://pypi.org/project/tkinterdnd2/)

```powershell
uv sync --locked --extra desktop --group bundle
uv run --locked --extra desktop --group bundle python packaging/build_windows.py
```

The build writes a local ZIP and an unpacked `artifacts/PrintFlow/` folder. Distribute the complete ZIP. The Windows binary is unsigned.

For a smoke check, extract the ZIP to a new folder, double-click `PrintFlow.exe`, and import the original bilingual lecture or a copy in a path with spaces and Chinese characters. In automatic direction with four pages per sheet, check both preview sheets, export, and open the result in an independent PDF viewer. The five-page demo must produce two A4 sheets with only the review slide on the second sheet. The local acceptance run used Windows 11 x64 and a 144 DPI desktop. Compatibility on a clean Windows installation and additional architectures remains to be checked.
