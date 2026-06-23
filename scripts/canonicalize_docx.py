#!/usr/bin/env python3
"""Canonicalize a DOCX by re-serializing through python-docx.

Usage: python3 canonicalize_docx.py <docx_path>

This opens the DOCX with python-docx, then saves to a temp file and
replaces the original. This forces python-docx to re-serialize the XML,
fixing any inconsistencies from raw lxml patching (e.g. element ordering,
namespace declarations, whitespace normalization).

Exit code: 0 on success, 1 on failure.
"""
import sys, os, tempfile, shutil
from docx import Document


def canonicalize(docx_path: str) -> None:
    """Re-serialize a DOCX through python-docx to fix XML inconsistencies."""
    tmp_fd, tmp_path = tempfile.mkstemp(suffix='.docx')
    os.close(tmp_fd)
    try:
        doc = Document(docx_path)
        doc.save(tmp_path)
        shutil.move(tmp_path, docx_path)
        print(f"Canonicalized: {docx_path}")
    except Exception as e:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        print(f"Error canonicalizing {docx_path}: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 canonicalize_docx.py <docx_path>")
        sys.exit(1)
    path = sys.argv[1]
    if not os.path.exists(path):
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    canonicalize(path)


if __name__ == '__main__':
    main()
