---
name: audit-citations
description: Use this skill when checking whether all Pandoc citations in Markdown chapters match the BibTeX database and whether references are complete and non-fabricated.
---

# Citation Audit Skill

Use this skill before DOCX export.

## Required files
- `chapters/`
- `references/references.bib`

## Checks
1. Extract all Markdown citation keys (`[@key]`, `[@key1; @key2]`, `[-@key]`).
2. Extract all BibTeX keys from `references/references.bib`.
3. Report missing keys, unused keys, malformed citations.
4. Warn about placeholder keys.

## Script
Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"`
