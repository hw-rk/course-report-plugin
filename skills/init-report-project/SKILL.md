---
name: init-report-project
description: Use this skill when starting a new Chinese course report project — it scaffolds chapters/, references/, template/, figures/, and metadata.yaml from plugin templates into the current working directory.
---

# Init Report Project Skill

Use this skill to scaffold a new course report project.

## What it does
- Copies the project skeleton from `${CLAUDE_PLUGIN_ROOT}/templates` into the current working directory.
- Creates `figures/original/`, `figures/processed/`, and `outputs/`.
- Copies `reference.docx` and `gb-t-7714-2015-numeric.csl` to `template/`.
- Never overwrites existing files — skips them with a message.

## Required input
None. The skill reads templates from the plugin and writes to `$PWD`.

## Output
A ready-to-write project skeleton:

```
.
├── chapters/
│   ├── 00_abstract.md
│   ├── 01_introduction.md
│   ├── 02_technology_foundation.md
│   ├── 03_applications.md
│   ├── 04_key_technologies.md
│   ├── 05_challenges.md
│   ├── 06_future_trends.md
│   └── 07_conclusion.md
├── references/
│   ├── references.bib
│   └── literature_matrix.md
├── template/
│   ├── reference.docx
│   └── gb-t-7714-2015-numeric.csl
├── figures/
│   ├── original/
│   └── processed/
├── outputs/
├── metadata.yaml
└── report.md
```

## Command
Run: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/init_report_project.sh"`

## Next steps after init
1. `/course-report-plugin:build-outline` — design the report structure
2. `/course-report-plugin:search-literature` — find and verify references
3. `/course-report-plugin:draft-chapter` — write each chapter
4. `/course-report-plugin:audit-citations` — check citations before export
5. `/course-report-plugin:export-docx` — build the final Word document
