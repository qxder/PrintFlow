# PrintFlow

[English](README.md) | [简体中文](README.zh-CN.md)

[在线体验](https://qxder.github.io/PrintFlow/) · [下载 Windows 桌面版](https://github.com/qxder/PrintFlow/releases) · [使用文档](docs/user-guide.zh-CN.md)

PrintFlow 是面向大学生的课件打印工具。它能增强浅色文字、减轻均匀深底的耗墨，并将多张课件排到一张 A4 纸上。可直接使用网页版，也可运行 Windows 桌面版或 CLI。三个入口均在本地处理文件，无需上传、注册账号或付费。网页版和桌面版首次启动时分别跟随浏览器语言和 Windows 显示语言。通过工具栏选择 **English** 或 **简体中文** 可即时切换并保存偏好，应用内帮助也会同步切换。

## 网页版

![网页版将四页合一的原始与增强效果并排呈现](docs/web-print-preview.png)

拖入 PDF 或选择示例课件，然后设置处理模式、每张纸页数和 A4 方向。可翻页检查实际排版和增强效果，再点击 **下载 PDF**。手机窄屏会将对照页改为上下排列。[手机预览截图](docs/web-mobile-preview.png)

本地启动使用 Node.js 24 LTS。

```powershell
cd web
npm ci
npm run dev
```

打开 `http://localhost:5173/PrintFlow/`。生产预览可执行 `npm run build` 和 `npm run preview`，再打开 `http://localhost:4173/PrintFlow/`。静态产物位于 `web/dist/`。[Pages 工作流](.github/workflows/pages.yml)的目标是 [GitHub Pages 项目地址](https://qxder.github.io/PrintFlow/)。仓库将 Pages 来源设为 GitHub Actions 后即可使用该工作流。

## Windows 桌面版

![Windows 桌面版在 150% 缩放下以中文显示增强后的 A4 打印预览](docs/desktop-print-preview.png)

将便携 ZIP 完整解压后，在 `PrintFlow` 文件夹中双击 `PrintFlow.exe`。保留同目录的 `_internal` 和 `licenses`。Windows x64 便携版无需预装 Python、uv 或 Git，也无需管理员权限。导入课件，调整版式，选择路径后点击 **导出 PDF**。可切换中英文和明暗主题，桌面版会在本机记住打印参数及最近文件。

使用 Python 3.12 和 uv，可以从源码启动或构建便携包。

```powershell
uv sync --locked --extra desktop
uv run --locked --extra desktop printflow-gui

uv sync --locked --extra desktop --group bundle
uv run --locked --extra desktop --group bundle python packaging/build_windows.py
```

x64 Windows 上构建后生成 `artifacts/PrintFlow/PrintFlow.exe` 和 `artifacts/PrintFlow-0.2.0-windows-x64.zip`。[技术选型、打包与验证说明](docs/desktop-packaging.zh-CN.md)

## 实际效果

![同两页课件的原色、普通灰度，以及桌面和浏览器真实导出的增强结果](docs/print-comparison-v02.png)

对比图取自实际导出的 A4 样张。[原创示例课件](examples/lecture-demo.pdf)共五页，包含中英文和彩色图表，混合三种页面尺寸。两个版本使用一致的增强和排版规则，PDF 渲染器的字体、抗锯齿和颜色转换可能有差异。可同时查阅 v0.1.0 的[原色 PDF](output/pdf/lecture-original.pdf)、[普通灰度 PDF](output/pdf/lecture-grayscale.pdf)和[增强 PDF](output/pdf/lecture-enhanced.pdf)。

## Windows 命令行

准备 Git、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Python 3.12。如果 uv 找不到 Python 3.12，可以先运行 `uv python install 3.12`。

```powershell
git clone https://github.com/qxder/PrintFlow.git
cd PrintFlow
uv sync --locked --no-dev --python 3.12
uv run --locked --no-dev printflow --version
```

### 生成打印版

```powershell
uv run --locked --no-dev printflow "examples/lecture-demo.pdf" -o "考前复习资料.pdf" --nup 4 --mode enhanced --paper a4 --orientation auto --dpi 300 --border
uv run --locked --no-dev printflow "课程课件.pdf" -o "原色讲义.pdf" --nup 2 --mode original
uv run --locked --no-dev printflow --help
```

省略 `-o` 时，输出保存在源文件旁，文件名为 `<原文件名>-printflow.pdf`。含空格的路径请加引号。PrintFlow 会显示处理进度，原文件和所有现有输出都受到防覆盖保护。打印时，在 PDF 阅读器中选择 A4、实际大小和每张纸一页。导出文件已经完成多页合一排版。

| 参数 | 选项和默认值 |
| --- | --- |
| `--mode` | `original` 保留颜色、矢量图形和已有的可选择文字。`grayscale` 转普通灰度。默认的 `enhanced` 增强偏浅的文字和重点，并处理大面积均匀深底。 |
| `--nup` | 每张纸放 `1`、`2`、`4` 或 `8` 页，默认 `1`。按从左到右、从上到下的顺序放置，保持宽高比，末页空位留白。 |
| `--paper`、`--orientation` | 纸张支持 A4。`portrait` 是 CLI 的默认值，另支持横向 `landscape` 和自动 `auto`。两个图形界面默认自动方向。 |
| `--margin`、`--gap`、`--border` | 外边距默认 `10` 毫米，页间距默认 `4` 毫米，可为排入的课件添加边框。 |
| `--dpi` | 栅格模式按成品纸面尺寸渲染，支持 `150`、`300`（默认）和 `600`。 |
| `--contrast`、`--emphasis` | 分别调节增强模式下的局部对比度和彩色强调，范围为 `0` 到 `2`，默认均为 `1`。设为 `0` 时，整页深底检测仍会生效。 |

## 增强原理

先计算灰度，再比较每个像素和它周围的亮度。一笔浅灰字只要比附近的底色稍暗，就可以选择性地加深。彩色部分还会根据饱和度和亮度获得额外加深，文字笔画比大片色块更容易触发，因此图表仍保留灰阶，浅色高亮也能保留。若四周和大部分页面都是相近的深色，程序就把这页的明暗关系翻转，让深底变浅、亮字变深。

增强还会对部分亮度相近的冷暖色做小幅灰阶偏移，帮助区分图表系列。自动方向会比较同一份课件的横向和纵向排版，优先让各页的缩放后的尺寸都尽量可读，再考虑总有效面积。两种界面都用正式导出引擎生成预览。网页版把 PDF.js、pdf-lib 和 TypeScript 处理放在 Worker 中运行，桌面版与 CLI 共用 PDFium、pypdf 和 Python 处理逻辑。

## 已知限制

- 灰度和增强版是栅格 PDF，文字无法搜索、选择或复制。提高 DPI 能让原本的矢量文字在栅格化时更细致，但无法找回低清截图中已经丢失的细节。
- 增强依据的是像素特征，无法保证还原课件中颜色承载的全部含义。灰度接近的图例仍可能难以区分，照片和极小的字也可能更适合普通灰度。浅底页面上的局部深色面板可能保留原有深度。
- 导出的是静态页面内容，交互表单、批注、链接和书签不会保留。加密 PDF 需要先提供已解锁的副本。
- 网页版依赖 Web Workers、OffscreenCanvas 和 CompressionStream。本轮浏览器实测使用 Edge。网页输入上限为 128 MiB，压缩后输出上限为 384 MiB。部分设备的 600 DPI 任务可能更早触及内存或画布限制，可转用桌面版。桌面栅格引擎逐页写入磁盘。
- 复杂 PDF 中的特殊图形和字体可能受渲染器限制。Windows 便携包已在本机测试，兼容性还需在其他 Windows 环境验证。

## 开发与路线图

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

| 路径 | 用途 |
| --- | --- |
| `web/` | 浏览器界面、Worker、静态构建及浏览器测试 |
| `src/printflow/` | 桌面界面、CLI、PDF 引擎、排版及灰度增强 |
| `tests/` | Python 回归测试和共享排版与色调样例 |
| `packaging/` | Windows 便携包构建及许可证 |
| `examples/` | 原创课件和样例生成脚本 |
| `output/pdf/` | 原创课件生成的打印样张 |
| `docs/` | 效果对比和第三方依赖许可 |
| `.github/workflows/` | Python 和 Web 测试及 GitHub Pages 部署 |

下一版优先收集原创或开放授权的课件，用黑白打印机实测浅色小字、局部深底和近似灰度的图表，再据此调整默认参数，判断是否有必要增加照片友好预设。

重新生成样例时，从 [Noto Sans SC 项目目录](https://github.com/google/fonts/tree/main/ofl/notosanssc) 下载 TrueType 字体，保存为 `NotoSansSC.ttf`，并为要生成的 PDF 选用新的路径。

```powershell
uv sync --locked --group examples
uv run --locked --group examples python examples/make_demo.py --font NotoSansSC.ttf --source "教学样例.pdf" --proof-dir "打印样张" --comparison "打印样张/效果对比.png"
```

## 许可证

项目采用 [MIT License](LICENSE)。运行依赖与样例嵌入字体的许可见[第三方许可说明](docs/dependency-licenses.zh-CN.md)，版本变更见 [CHANGELOG.md](CHANGELOG.md)。
