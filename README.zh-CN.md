# PrintFlow

[English](README.md) | [简体中文](README.zh-CN.md)

[在线体验](https://qxder.github.io/PrintFlow/) · [Windows 发布页](https://github.com/qxder/PrintFlow/releases) · [使用指南](docs/user-guide.zh-CN.md) · [业务需求与交付](docs/business-requirements.zh-CN.md)

PrintFlow 将课程 PDF 整理为适合开卷考试的 A4 讲义，把黑白增强、多页合一和成品预览放在同一个流程里。网页版、Windows 桌面版和命令行都在你的设备上处理文档。

## 为什么做 PrintFlow

这个项目来自开发者本人准备大学开卷考试的经历。教师提供的课件页数多，逐页打印耗纸。改用黑白打印后，彩色重点、浅色文字和部分图表又难以辨认，深色课件底色也会增加墨粉消耗。手动调整每张纸的页数、方向和边距比较繁琐，也难以直观比较成品效果。使用部分在线转换工具还需要上传课件。

PrintFlow 的目标是让学生在打印前就能检查讲义，在减少用纸的同时给小字留足空间。[业务需求与验证方案](docs/business-requirements.zh-CN.md)以这段亲历场景为起点。

## 从课件到可打印讲义

1. 打开本地 PDF，或在网页版载入原创的五页示例课件。
2. 选择**原始**保留颜色和已有的可选择文字，选择**普通灰度**转换为灰阶，或用**增强黑白**改善浅色细节和较均匀的深底。
3. 在每张 A4 上排入 **1、2、4 或 8** 页课件。纸张方向可自动判断或手动选择，并可调整边距、间距及边框。
4. 翻页检查成品预览，特别是最后一张。导出 PDF 后，在打印对话框选择 A4、实际大小及每张纸一页。多页合一已在导出的 PDF 中完成。

网页版在宽屏上并排展示原始与处理效果，Windows 版可切换「原始效果」查看对照。两个界面都支持中英文实时切换并记住偏好。

![相同课件的原色、普通灰度及 Windows、网页版实际导出的增强效果](docs/print-comparison-v02.png)

图中取样自实际导出的 PDF。示例课件共五页，四页合一后得到一个两页的 A4 PDF，第二页只排最后一页课件。对照图展示的是屏幕上的输出效果。墨粉节省和小字可读性仍需实物打印验证。[原创示例课件](examples/lecture-demo.pdf) · [网页预览](docs/web-print-preview.png) · [Windows 预览](docs/desktop-print-preview.png) · [窄屏预览](docs/web-mobile-preview.png)

## 快速开始

| 入口 | 使用方式 |
| --- | --- |
| 网页版 | 用受支持的浏览器打开网站，载入本地 PDF。[在线体验 PrintFlow](https://qxder.github.io/PrintFlow/) |
| Windows 桌面版 | 完整解压 x64 便携 ZIP，保留同目录的依赖文件夹并运行 `PrintFlow.exe`。发布页暂无对应 ZIP 时，可从源码构建。[发布页](https://github.com/qxder/PrintFlow/releases) · [Windows 打包说明](docs/desktop-packaging.zh-CN.md) |
| 命令行 | 使用 Python 3.12 和 uv，按可复现的参数转换 PDF。[从源码运行](#从源码运行) |

### 从源码运行

从仓库根目录使用 Node.js 24 LTS 启动网页。Vite 启动后打开 `http://localhost:5173/PrintFlow/`。若要检查生产构建，执行 `npm run build` 和 `npm run preview`，然后打开 `http://localhost:4173/PrintFlow/`。

```powershell
cd web
npm ci
npm run dev
```

从仓库根目录使用 Python 3.12 和 uv 启动 Windows 桌面版。

```powershell
uv sync --locked --extra desktop --python 3.12
uv run --locked --extra desktop printflow-gui
```

也可以用命令行导出示例讲义。

```powershell
uv sync --locked --no-dev --python 3.12
uv run --locked --no-dev printflow "examples/lecture-demo.pdf" -o "考前复习资料.pdf" --nup 4 --mode enhanced --paper a4 --orientation auto --dpi 300 --border
uv run --locked --no-dev printflow --help
```

CLI 默认一页一张、纵向排版。省略 `-o` 时，会在源文件旁生成带 `-printflow.pdf` 后缀的新文件，并保护已有文件免于覆盖。[打印设置](docs/user-guide.zh-CN.md)

## 技术方案

网页版使用 PDF.js、pdf-lib 和 TypeScript Worker。桌面版与 CLI 共用基于 PDFium 和 pypdf 的 Python 处理流程。每个界面的预览与导出共用该端的排版和处理逻辑，两端通过共享排版和色调样例校验一致性。PDF 渲染器在字体、抗锯齿和颜色转换方面可能存在差异。[技术方案与取舍](docs/business-requirements.zh-CN.md#技术方案)

灰度与增强导出为栅格 PDF。接近的原色仍可能难以区分，提高 DPI 也无法恢复原始文件里已丢失的细节。输出包含静态页面内容，加密 PDF 需使用已解锁副本。网页输入上限为 128 MiB，压缩后输出上限为 384 MiB，部分设备可能提前触及运行限制。[常见问题](docs/user-guide.zh-CN.md#常见问题)

## 工程交付

每项业务需求都对应可观察的验收条件。GitHub Actions 执行 Python 和 Web 检查，Pages 配置完成后从 `main` 发布静态网页。Windows 便携 ZIP 有独立的构建和冒烟验证步骤。[验收与发布流程](docs/business-requirements.zh-CN.md#交付流程) · [CI](.github/workflows/ci.yml) · [Pages 工作流](.github/workflows/pages.yml) · [变更记录](CHANGELOG.md)

| 路径 | 用途 |
| --- | --- |
| [`web/`](web/) | 网页界面、PDF Worker、静态构建和浏览器测试 |
| [`src/printflow/`](src/printflow/) | Windows 界面、CLI、PDF 管线、排版和增强 |
| [`tests/`](tests/) | Python 回归测试与共享排版、色调样例 |
| [`examples/`](examples/) 和 [`output/pdf/`](output/pdf/) | 原创课件、PDF 样张及生成脚本 |
| [`packaging/`](packaging/) 和 [`docs/`](docs/) | 便携包构建、需求、指南和项目验证材料 |

PrintFlow 采用 [MIT 许可证](LICENSE)。[第三方许可](docs/dependency-licenses.zh-CN.md)
