# Quickstart

## Natural Language Entry

Inside Claude Code, run:

```
/course-report-plugin:write-course-report
```

Then describe your report in natural language, for example:

> 我想写一篇中文课程报告，题目暂定为《数字孪生驱动的智能制造设备预测性维护方法研究》。帮我从零开始完成这篇报告的项目内容生成与 DOCX 导出测试。

The plugin will help design the structure, generate content, and export the final DOCX.

## Manual Workflow

For step-by-step control:

### 1. Init a project

```
/course-report-plugin:init-report-project
```

This scaffolds `chapters/`, `references/`, `template/`, `figures/`, `outputs/`, `metadata.yaml`, and `report.md` into your current working directory. Existing files are never overwritten — they are skipped.

### 2. Edit metadata

Open `metadata.yaml` and fill in your report title, author, and keywords.

### 3. Build an outline

```
/course-report-plugin:build-outline
```

### 4. Find literature

```
/course-report-plugin:search-literature
```

This populates `references/references.bib` and `references/literature_matrix.md`.

### 5. Draft chapters

```
/course-report-plugin:draft-chapter
```

Write each chapter in `chapters/` using Pandoc citation syntax (`[@key]`).

### 6. Audit citations

```
/course-report-plugin:audit-citations
```

Run this before export to catch missing or malformed citations.

### 7. Process figures

```
/course-report-plugin:manage-figures
```

Place originals in `figures/original/` and processed versions in `figures/processed/`.

### 8. Export DOCX

```
/course-report-plugin:export-docx
```

The final document lands in `outputs/report_final.docx`.

### 9. Layout images in DOCX

```
/course-report-plugin:layout-docx-images
```

## Validation

Validation runs automatically during export. To run manually:

```bash
python3 scripts/canonicalize_docx.py outputs/report_final.docx
python3 scripts/verify_styles.py outputs/report_final.docx
python3 scripts/validate_docx.py outputs/report_final.docx
```

Note: `validate_docx.py` requires LibreOffice (`soffice`).

## See Also

- `examples/robot-vision-measurement-report/` — a complete example report
- `CHANGELOG.md` — version history
- `CONTRIBUTING.md` — how to contribute
