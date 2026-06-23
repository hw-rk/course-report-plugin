---
name: export-docx
description: Use this skill when exporting a Markdown-based Chinese course report to DOCX using Pandoc, CSL references, reference.docx, and DOCX post-processing.
---

# Export DOCX Skill

Use this skill to build the final Word document.

## Required files
- `metadata.yaml`, `chapters/`, `references/references.bib`
- `template/reference.docx`, `template/gb-t-7714-2015-numeric.csl`

If the project does not have a `template/` directory, use plugin templates as fallback.

## Build sequence
1. Preflight → 2. Citation audit → 3. Merge chapters → 4. Pandoc + citeproc → 5. Apply reference.docx + CSL → 6. Post-processing (patch_styles, patch_images) → 7. Canonicalize (re-serialize) → 8. Verify styles → 9. Validate DOCX → 10. Save to `outputs/`.

## Command
Run: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/build_docx.sh"`

## Formatting goals

### Style specification

| Style | eastAsia (CJK) | ascii/hAnsi/cs (Latin) | Size | Bold | Spacing |
|---|---|---|---|---|---|
| Normal / BodyText | SimSun (宋体) | Times New Roman | 12pt (小四) | No | before=0, after=0, line=360, firstLine=480 |
| Heading1 | SimHei (黑体) | Times New Roman | 14pt | Yes | before=240, after=120, line=360 |
| Heading2 | SimHei (黑体) | Times New Roman | 12pt (小四) | Yes | before=120, after=60, line=360 |
| Heading3 | SimHei (黑体) | Times New Roman | 12pt (小四) | Yes | before=120, after=0, line=360 |

### Table formatting (three-line style)

All tables use strict three-line (三线表) academic format:

| Feature | Specification |
|---|---|
| Top border | Single, 1.5pt (sz=12), black |
| Bottom border | Single, 1.5pt (sz=12), black |
| Left/Right borders | None (nil) |
| Vertical grid lines | None (nil) |
| Horizontal grid lines (data rows) | None (nil) |
| Header row bottom border | Single, 0.5pt (sz=8), black |
| Header font | SimHei, bold, centered |
| Data font | SimSun, 10.5pt, centered (first col left-aligned) |
| Row splitting  | Prevented |

Other features: GB/T 7714-2015 numeric style, TOC, page numbers, three-line tables, formula numbering, figure captions.

## Post-processing

1. `patch_styles.py` — applies style spec, run-level hybrid fonts, page numbers, TOC, three-line tables.
2. `patch_docx_images.py` — inserts figures at `{{figure:fig-XX}}` placeholders (caption from figures.yaml only).
3. `canonicalize_docx.py` — re-serializes through python-docx to fix XML inconsistencies.
4. `verify_styles.py` — audits style compliance (auto-run after build, fails build on error).
5. `validate_docx.py` — checks structural integrity, includes mandatory LibreOffice PDF conversion (auto-run after build, fails build on error).

## Figure captions policy

- Captions are defined in `figures/figures.yaml`.
- Place `{{figure:fig-XX}}` in markdown where the figure should appear.
- **Do NOT write a separate caption line in markdown** — the plugin auto-inserts it.
- If a user-written caption (starting with "图", "Figure", or "FIG") is detected next to a placeholder, it is removed to avoid duplication.
