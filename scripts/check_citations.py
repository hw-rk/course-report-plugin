#!/usr/bin/env python3
"""Check Pandoc citations against BibTeX references."""
import re, sys, argparse
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--chapters', default='chapters')
    p.add_argument('--bib', default='references/references.bib')
    args = p.parse_args()

    chapters_dir = Path(args.chapters)
    bib_path = Path(args.bib)

    if not chapters_dir.exists():
        print(f"Chapters dir not found: {chapters_dir}")
        sys.exit(1)
    if not bib_path.exists():
        print(f"Bib file not found: {bib_path}")
        sys.exit(1)

    citation_pattern = re.compile(r"\[@([A-Za-z0-9:_\-]+)\]")
    bibkey_pattern = re.compile(r"@\w+\{([^,]+),")

    used = set()
    for fpath in sorted(chapters_dir.glob("*.md")):
        text = fpath.read_text(encoding="utf-8")
        used.update(citation_pattern.findall(text))

    # Also check report.md
    report_md = Path("report.md")
    if report_md.exists():
        text = report_md.read_text(encoding="utf-8")
        used.update(citation_pattern.findall(text))

    bibkeys = set()
    bib = bib_path.read_text(encoding="utf-8")
    bibkeys.update(bibkey_pattern.findall(bib))

    missing = sorted(used - bibkeys)
    unused = sorted(bibkeys - used)

    print("Used citation keys:", sorted(used))
    print("BibTeX keys:", sorted(bibkeys))

    if missing:
        print("\nMissing keys in references.bib:")
        for key in missing:
            print("-", key)

    if unused:
        print("\nUnused BibTeX entries:")
        for key in unused:
            print("-", key)

    if missing:
        sys.exit(1)
    else:
        print("\nAll citations matched.")
