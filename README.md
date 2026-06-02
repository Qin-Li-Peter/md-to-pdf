# MD to PDF

一个面向中文排版特别优化的 Markdown 转 PDF 工具，也可以作为 Codex skill 使用。

它适合把日常报告、说明文档、中文笔记、表格型 Markdown 内容稳定转换成干净的黑白 PDF。脚本不依赖完整 Markdown 引擎，而是用 ReportLab 直接渲染常用 Markdown 子集，便于在自动化任务里重复使用。

## 特性

- 中文友好：优先使用 macOS 宋体 `Songti SC`，显式区分 Regular 和 Bold 字体。
- 标点正常：使用中文字体渲染正文，避免中文标点位置异常。
- 粗体有效：`**加粗**` 和 `__加粗__` 会显式切换到宋体粗体。
- 黑白输出：文字、表格、边框、分割线均为黑色，表格和引用背景保持白色。
- 无生成时间：不会在正文中加入生成时间，并在可用时清理 PDF 元数据中的 `/CreationDate` 和 `/ModDate`。
- 支持常用 Markdown：标题、段落、列表、引用、水平线、链接、图片 alt 文本、行内代码和 pipe table。

## 使用方式

从 Markdown 文件生成 PDF：

```bash
python3 scripts/create_pdf.py --input report.md --output report.pdf
```

直接从 Markdown 文本生成 PDF：

```bash
python3 scripts/create_pdf.py --text "# 标题\n正文" --output report.pdf
```

指定 PDF 标题：

```bash
python3 scripts/create_pdf.py --input report.md --output report.pdf --title "中文报告"
```

## 作为 Codex Skill 使用

将整个目录放入 Codex skills 目录：

```bash
cp -R md-to-pdf "${CODEX_HOME:-$HOME/.codex}/skills/md-to-pdf"
```

查看已安装的 skills：

```bash
find "${CODEX_HOME:-$HOME/.codex}/skills" -maxdepth 2 -name SKILL.md -print
```

安装后，可以直接让 Codex 使用 `$md-to-pdf` 将 Markdown 文件转换成 PDF。

## 依赖

脚本需要 Python 3 和 ReportLab：

```bash
pip install reportlab
```

如果安装了 `pypdf`，脚本会额外清理 PDF 的生成时间元数据：

```bash
pip install pypdf
```

在 Codex desktop 的 bundled Python 环境中，通常已经具备所需 PDF 依赖。

## 字体说明

在 macOS 上，脚本优先使用：

- `/System/Library/Fonts/Supplemental/Songti.ttc`
- Regular 子字体：`STSongti-SC-Regular`
- Bold 子字体：`STSongti-SC-Bold`

如果系统没有宋体候选字体，会自动回退到其他可用中文字体或 ReportLab 内置字体。
