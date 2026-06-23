---
name: manage-figures
description: Use this skill when collecting, renaming, validating, resizing, cropping, compressing, or preparing images for a Chinese course report or DOCX export workflow.
---

# Manage Figures Skill

Use this skill to prepare image assets before DOCX export.

## Expected project structure
```
figures/
├── original/
├── processed/
└── figures.yaml
```

## Capabilities
1. Collect images from user-provided paths.
2. Rename images consistently.
3. Convert images to PNG or JPEG.
4. Resize by width, height, or max dimension.
5. Crop using pixel coordinates or percentages.
6. Compress images.
7. Generate or update `figures/figures.yaml`.

## Command
Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/manage_figures.py"`

## Rules
Do not overwrite original images. Processed images go to `figures/processed/`. Prefer high-resolution images.
