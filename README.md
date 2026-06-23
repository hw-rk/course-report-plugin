# Course Report Plugin

A Claude Code plugin for Chinese course report generation, literature workflow, citation auditing, DOCX export, figure layout, and academic-style formatting.

## Status

Current version: `v0.1.0-beta.1`

This project is currently in beta. Core workflows are available, but formula export and natural-language workflow behavior still need further validation.

## Features

- Initialize a course report project.
- Generate report structure from natural-language requirements.
- Draft Chinese course report chapters.
- Manage BibTeX references and Pandoc citations.
- Audit missing or unused citation keys.
- Generate and process figures.
- Export Markdown chapters to DOCX.
- Apply Chinese academic formatting.
- Convert Word tables to three-line tables.
- Insert figures and captions.
- Validate DOCX structure and style.

## Requirements

- Claude Code
- Python 3.10+
- Pandoc
- Optional: LibreOffice for render validation
- Python packages listed in `requirements.txt`

## Installation

Clone this repository:

```bash
git clone https://github.com/<your-username>/course-report-plugin.git
```

Load it in a report project:

```bash
cd /path/to/your-report-project
claude --plugin-dir /path/to/course-report-plugin
```

## Quickstart

Inside Claude Code:

```text
/course-report-plugin:init-report-project
```

For a natural-language report workflow:

```text
/course-report-plugin:write-course-report
```

Example prompt:

```text
I want to write a Chinese course report on "Digital-twin-driven predictive maintenance for intelligent manufacturing equipment". Please help me design the structure, generate the project content, add references, tables and figures, and export the final DOCX.
```

## Main Skills

| Skill | Purpose |
|---|---|
| `init-report-project` | Initialize a report project |
| `write-course-report` | Start from natural-language report requirements |
| `build-outline` | Build a report outline |
| `draft-chapter` | Draft report chapters |
| `search-literature` | Support literature planning |
| `audit-citations` | Check citation consistency |
| `manage-figures` | Process figures |
| `layout-docx-images` | Insert figures and captions into DOCX |
| `export-docx` | Export final DOCX |

## Project Structure

```
.
├── .claude-plugin/       # Plugin manifest
├── agents/               # Claude Code agent definitions
├── skills/               # Slash commands (SKILL.md per skill)
├── scripts/              # Python and Bash build/validation scripts
├── templates/            # Project skeleton for init
├── tests/                # Smoke tests and fixtures
├── examples/             # Example report projects
├── hooks/                # Claude Code lifecycle hooks
└── package.json          # Plugin dependencies (npm)
```

## Default Formatting

- Chinese body text: SimSun, 12 pt
- English and numbers: Times New Roman
- Line spacing: 1.5
- First-line indent: 2 Chinese characters
- Heading 1: SimHei, 14 pt, bold
- Heading 2: SimHei, 12 pt, bold
- Heading 3: SimHei or SimSun, 12 pt, bold
- Tables: three-line table style
- References: GB/T 7714 numeric style

## Validation

Run:

```bash
claude plugin validate .
claude plugin validate . --strict
bash scripts/smoke_test.sh
```

## Known Limitations

- Formula export still needs further validation across environments.
- AI-generated references should be manually checked before academic submission.
- Natural-language workflows may require user confirmation for report structure.
- Complex floating image layout is not yet fully supported.

## License

MIT
