---
name: layout-docx-images
description: Use this skill when inserting, replacing, resizing, centering, captioning, or post-processing images inside a DOCX report.
---

# Layout DOCX Images Skill

Use this skill after DOCX export or when a Word document needs image layout repair.

## Required files
- `report_final.docx`
- `figures/figures.yaml`
- `figures/processed/`

## Capabilities (v0.1)
1. Insert inline images at `{{figure:fig-XX}}` placeholder positions.
2. Replace image placeholders.
3. Set image width/height, preserve aspect ratio.
4. Center images. Add figure captions.
5. Keep image and caption close together.
6. Trigger DOCX canonicalization after image layout changes (build pipeline).

## Command
Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/patch_docx_images.py"`

## Rules
- Prefer inline centered images for stability. Never corrupt the DOCX. Always create a .bak.docx backup before modifying.
- Placeholders (`{{figure:fig-XX}}`) in markdown: the caption is taken from `figures.yaml`. **Do NOT write a separate caption line in the markdown file** — it will be detected and removed automatically.
- If a user-written caption exists immediately after the placeholder starting with "图", "Figure", or "FIG", it is treated as a duplicate and removed.
- Run `manage-figures` first to generate processed images in `figures/processed/`.
- After all patching, the build pipeline runs `canonicalize_docx.py` to re-serialize the DOCX through
  python-docx, fixing any XML namespace inconsistencies introduced by raw XML manipulation.
