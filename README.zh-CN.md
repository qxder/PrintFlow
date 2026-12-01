# PrintFlow

[English](README.md)

PrintFlow 是面向大学生的本地课件打印工具。准备开卷考试时，彩色课件直接黑白打印，浅色批注容易看不清，不同颜色的重点可能变成相近的灰色，整页深色背景也比较耗墨。PrintFlow 可增强课件的黑白打印效果，并将多张课件排到一张 A4 纸上。转换在 Windows 本地完成，无需上传文件、注册账号或调用收费 API。

## 实际效果

![同两页课件的原色、普通灰度和增强效果。浅色文字变深，均匀的深色底变浅。](docs/print-comparison.png)

对比图取自三份实际导出的 A4 横向四页合一样张。浅底页上的红蓝重点和浅灰注释在增强后更深，高亮底色仍较浅。深底页的背景变成白色，浅字变成深字。[原创示例课件](examples/lecture-demo.pdf) 共五页，包含中文、英文和彩色图表，混合三种页面尺寸。可下载完整样张查看排版。[原色 PDF](output/pdf/lecture-original.pdf) · [普通灰度 PDF](output/pdf/lecture-grayscale.pdf) · [增强 PDF](output/pdf/lecture-enhanced.pdf)

## Windows 安装

准备 Git、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Python 3.12。如果 uv 找不到 Python 3.12，可以先运行 `uv python install 3.12`。

```powershell
git clone https://github.com/qxder/PrintFlow.git
cd PrintFlow
uv sync --locked --no-dev --python 3.12
uv run --locked --no-dev printflow --version
```

## 生成打印版

```powershell
uv run --locked --no-dev printflow "examples/lecture-demo.pdf" -o "考前复习资料.pdf" --nup 4 --mode enhanced --paper a4 --orientation landscape --dpi 300 --border
uv run --locked --no-dev printflow "课程课件.pdf" -o "原色讲义.pdf" --nup 2 --mode original
uv run --locked --no-dev printflow --help
```

省略 `-o` 时，输出保存在源文件旁，文件名为 `<原文件名>-printflow.pdf`。含空格的路径请加引号。PrintFlow 会显示处理进度，原文件和所有现有输出都受到防覆盖保护。打印时，在 PDF 阅读器中选择 A4、实际大小和每张纸一页。导出文件已经完成多页合一排版。

| 参数 | 选项和默认值 |
| --- | --- |
| `--mode` | `original` 保留颜色、矢量图形和已有的可选择文字。`grayscale` 转普通灰度。默认的 `enhanced` 增强偏浅的文字和重点，并处理大面积均匀深底。 |
| `--nup` | 每张纸放 `1`、`2`、`4` 或 `8` 页，默认 `1`。按从左到右、从上到下的顺序放置，保持宽高比，末页空位留白。 |
| `--paper`、`--orientation` | 纸张支持 A4。`portrait` 为纵向（默认），`landscape` 为横向。 |
| `--margin`、`--gap`、`--border` | 外边距默认 `10` 毫米，页间距默认 `4` 毫米，可为排入的课件添加边框。 |
| `--dpi` | 栅格模式按成品纸面尺寸渲染，支持 `150`、`300`（默认）和 `600`。 |
| `--contrast`、`--emphasis` | 分别调节增强模式下的局部对比度和彩色强调，范围为 `0` 到 `2`，默认均为 `1`。设为 `0` 时，整页深底检测仍会生效。 |

## 增强原理

先计算灰度，再比较每个像素和它周围的亮度。一笔浅灰字只要比附近的底色稍暗，就可以选择性地加深。彩色部分还会根据饱和度和亮度获得额外加深，文字笔画比大片色块更容易触发，因此图表仍保留灰阶，浅色高亮也能保留。若四周和大部分页面都是相近的深色，程序就把这页的明暗关系翻转，让深底变浅、亮字变深。

灰度和增强模式按打印尺寸逐页渲染，将每页的灰度图无损压缩后直接写入 PDF。原色模式直接把 PDF 的绘图指令排到纸上。

## 已知限制

- 灰度和增强版是栅格 PDF，文字无法搜索、选择或复制。提高 DPI 能让原本的矢量文字在栅格化时更细致，但无法找回低清截图中已经丢失的细节。
- 增强依据的是像素特征，无法保证还原课件中颜色承载的全部含义。灰度接近的图例仍可能难以区分，照片和极小的字也可能更适合普通灰度。浅底页面上的局部深色面板可能保留原有深度。
- 导出的是静态页面内容，交互表单、批注、链接和书签不会保留。加密 PDF 需要先提供已解锁的副本。
- 源 PDF 包含很大的嵌入图像时，解码仍可能占用较多内存。矢量模式会暂存 PDF 对象，栅格模式单个输出文件上限为 10 GB。

## 开发与路线图

```powershell
uv sync --locked
uv run --locked pytest
```

| 路径 | 用途 |
| --- | --- |
| `src/printflow/` | CLI、PDF 导入和导出、灰度增强和 A4 排版 |
| `tests/` | 排版、渲染、命令行、原文件保护及内存回归测试 |
| `examples/` | 原创课件和样例生成脚本 |
| `output/pdf/` | 原创课件生成的打印样张 |
| `docs/` | 效果对比和第三方依赖许可 |
| `.github/workflows/ci.yml` | Windows 和 Ubuntu 上的 Python 3.12 测试 |

下一版优先收集原创或开放授权的课件，用黑白打印机实测浅色小字、局部深底和近似灰度的图表，再据此调整默认参数，判断是否有必要增加照片友好预设。

重新生成样例时，从 [Noto Sans SC 项目目录](https://github.com/google/fonts/tree/main/ofl/notosanssc) 下载 TrueType 字体，保存为 `NotoSansSC.ttf`，并为要生成的 PDF 选用新的路径。

```powershell
uv sync --locked --group examples
uv run --locked --group examples python examples/make_demo.py --font NotoSansSC.ttf --source "教学样例.pdf" --proof-dir "打印样张" --comparison "打印样张/效果对比.png"
```

## 许可证

项目采用 [MIT License](LICENSE)。运行依赖与样例嵌入字体的许可见[第三方许可说明](docs/dependency-licenses.md)，版本变更见 [CHANGELOG.md](CHANGELOG.md)。
