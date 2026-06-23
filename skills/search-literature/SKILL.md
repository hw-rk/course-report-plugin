---
name: search-literature
description: Use this skill when the user needs to search, verify, organize, or cite academic literature for a Chinese course report, literature review, technical survey, or academic writing task.
---

# Literature Search Skill

Use this skill to help the user build a reliable literature base for a course report.

## Goals
1. Clarify the research topic.
2. Identify search keywords in Chinese and English.
3. Find real, verifiable literature.
4. Record bibliographic metadata.
5. Generate or update `references/references.bib`.
6. Generate or update `references/literature_matrix.md`.
7. Never fabricate citations.

## Required project files
- `references/references.bib`
- `references/literature_matrix.md`
- `chapters/`

If they do not exist, create them only after confirming the project context.

## Citation policy
- Do not invent papers, authors, years, DOIs, journals, or URLs.
- Every citation key used in Markdown must exist in `references/references.bib`.
- Use Pandoc citation syntax: `[@key]`.
- Prefer recent, peer-reviewed, authoritative sources.
