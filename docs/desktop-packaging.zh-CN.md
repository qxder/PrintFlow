# Windows 桌面版打包

[English](desktop-packaging.md) | [简体中文](desktop-packaging.zh-CN.md)

界面使用 Python 标准库 Tkinter 和 ttk 主题控件。Windows 版 Python 自带 Tk，可以和 PDF 引擎打包为体积较小的便携软件。TkinterDnD2 提供文件拖入功能。PySide6 自带更丰富的控件、样式、打印 API 和辅助功能，也会引入 Qt 二进制文件和插件，按社区许可证再分发需要遵守 Qt 的 LGPLv3 或 GPLv3 条款。PrintFlow 的桌面界面主要用于设置参数和查看预览，因此采用 Tkinter/ttk。[Tkinter 文档](https://docs.python.org/3/library/tkinter.html) · [Qt for Python 许可](https://doc.qt.io/qtforpython-6/commercial/index.html)

PyInstaller 生成包含运行时、Tcl/Tk、TkDnD、PDFium 和 Python 依赖的便携目录。目录版启动时无需解压单文件包，相关许可证和声明也便于查找。应用清单使用当前用户权限，并声明支持每显示器 DPI 适配。[PyInstaller 文档](https://pyinstaller.org/en/stable/) · [TkinterDnD2 打包说明](https://pypi.org/project/tkinterdnd2/)

```powershell
uv sync --locked --extra desktop --group bundle
uv run --locked --extra desktop --group bundle python packaging/build_windows.py
```

构建产物包含本地 ZIP 和 `artifacts/PrintFlow/` 目录。分发时使用完整 ZIP。当前 Windows 可执行文件未签名。

快速验收时，先将 ZIP 解压到新目录并双击 `PrintFlow.exe`。导入原创双语课件，或使用一份路径含中文和空格的副本。设为自动方向、四页合一，检查两张预览后导出，再用独立的 PDF 阅读器打开。示例课件共五页，输出应为两张 A4，第二张只放置最后一页复习课件。本地验收使用 Windows 11 x64 和 144 DPI 显示环境。干净的 Windows 安装和其他架构仍需验证。
