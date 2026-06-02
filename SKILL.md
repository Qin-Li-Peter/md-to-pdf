---
name: md-to-pdf
description: Convert Markdown files or Markdown text into clean, Chinese-friendly black-and-white PDFs. Use when Codex needs to render .md content to PDF, produce a PDF report from Markdown, batch or repeat Markdown-to-PDF conversion, or create a PDF without colored fonts, colored table fills, or generated-time metadata.
---

# MD to PDF

## Quick Start

Use `scripts/create_pdf.py` whenever the user asks to convert Markdown into PDF.

```bash
python3 /path/to/md-to-pdf/scripts/create_pdf.py --input report.md --output report.pdf
```

If the user provides Markdown text directly, use `--text` instead of writing an intermediate Markdown file unless a file would be useful.

```bash
python3 /path/to/md-to-pdf/scripts/create_pdf.py --text "# 标题\n正文" --output report.pdf
```

## Workflow

1. Resolve the skill directory and run `scripts/create_pdf.py`.
2. Prefer the bundled Python runtime when available in Codex desktop, especially for bundled PDF dependencies.
3. Use `--title` only when the user wants an explicit PDF title; otherwise the script uses the first Markdown H1 or a generic fallback.
4. Return the absolute output path after conversion.

## Output Rules

- Do not add a generated timestamp or generation-time subtitle.
- Strip PDF `/CreationDate` and `/ModDate` metadata when `pypdf` is available.
- Keep text, table text, borders, horizontal rules, and headers black.
- Keep table and quote backgrounds white.
- Preserve readable layout for Chinese text and mixed Chinese/English content.
- Prefer Songti SC from `/System/Library/Fonts/Supplemental/Songti.ttc` on macOS, with explicit regular and bold subfonts.

## Supported Markdown

The script intentionally supports the common subset needed for repeatable report generation without requiring a full Markdown engine:

- H1-H4 headings
- paragraphs and blank lines
- unordered bullets
- simple numbered section headings
- blockquotes
- horizontal rules
- inline bold, links, images as alt text, and inline code
- pipe tables with repeat header rows
