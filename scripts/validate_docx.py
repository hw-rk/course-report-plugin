#!/usr/bin/env python3
"""Validate DOCX structural integrity and formatting compliance.

Usage: python3 validate_docx.py <docx_path>

Checks:
  1. ZIP integrity and expected member files.
  2. XML well-formedness for every XML/rels file.
  3. Relationship elements in word/_rels/document.xml.rels use correct namespace.
  4. Every image/media/footer/header relationship target exists in the archive.
  5. No residual Markdown '# ' patterns in document.xml text.
  6. Heading1, Heading2, Heading3 styles exist in styles.xml.
  7. Paragraph count in document.xml is non-zero.
  8. Mandatory: LibreOffice headless PDF conversion (fail on absence or error).
  9. Structured output with PASS/FAIL/WARN labels.
 10. Exit code is 0 only if zero FAIL results.
"""
import sys, os, zipfile, re, subprocess, tempfile, shutil
import xml.etree.ElementTree as ET

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
RELS_NS = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT_NS = 'http://schemas.openxmlformats.org/package/2006/content-types'

EXPECTED_MEMBERS = [
    '[Content_Types].xml',
    'word/document.xml',
    'word/styles.xml',
    'word/_rels/document.xml.rels',
]


def validate(docx_path):
    results = {'PASS': [], 'FAIL': [], 'WARN': []}

    def record(status, msg):
        results[status].append(msg)
        print(f"  {status:4s}: {msg}")

    try:
        with zipfile.ZipFile(docx_path, 'r') as zf:
            names = zf.namelist()

            # 1. Expected member files
            for exp in EXPECTED_MEMBERS:
                if exp in names:
                    record('PASS', f"Member: {exp}")
                else:
                    record('FAIL', f"Missing: {exp}")

            # 2. XML well-formedness
            for name in sorted(names):
                if name.endswith(('.xml', '.rels')):
                    try:
                        ET.parse(zf.open(name))
                        record('PASS', f"XML ok: {name}")
                    except ET.ParseError as e:
                        record('FAIL', f"XML err: {name}: {e}")

            # 3. Relationship namespace in document.xml.rels
            if 'word/_rels/document.xml.rels' in names:
                rels = ET.parse(zf.open('word/_rels/document.xml.rels')).getroot()
                for rel in rels:
                    tag = rel.tag
                    expected_tag = f'{{{RELS_NS}}}Relationship'
                    if tag == expected_tag:
                        record('PASS', f"Rels: {rel.get('Id')} ok")
                    else:
                        record('FAIL', f"Rels: wrong ns on {rel.get('Id', '?')}: tag={tag}")

                # Also check other .rels files
                for name in sorted(names):
                    if name.endswith('.rels') and name != 'word/_rels/document.xml.rels':
                        try:
                            rels2 = ET.parse(zf.open(name)).getroot()
                            for rel in rels2:
                                tag = rel.tag
                                if tag != expected_tag:
                                    record('FAIL', f"Rels {name}: wrong ns on {rel.get('Id', '?')}")
                        except Exception as e:
                            record('WARN', f"Rels {name}: could not parse: {e}")

            # 4. Image/media/footer/header target existence
            rels_paths = [n for n in names if n.endswith('.rels') and n.startswith('word/')]
            for rp in rels_paths:
                try:
                    rels = ET.parse(zf.open(rp)).getroot()
                    for rel in rels:
                        if rel.tag != f'{{{RELS_NS}}}Relationship':
                            continue
                        target = rel.get('Target', '')
                        rtype = rel.get('Type', '')
                        if any(kw in rtype.lower() for kw in ['image', 'media', 'footer', 'header']):
                            # Target is relative to the RELS file.
                            rel_parent = os.path.dirname(rp)  # word/_rels
                            base_dir = os.path.dirname(rel_parent)  # word/
                            full_target = os.path.normpath(
                                os.path.join(base_dir, target)
                            ).replace('\\', '/')
                            if full_target in names:
                                record('PASS', f"Target ok: {target} -> {full_target} ({rp})")
                            else:
                                record('FAIL', f"Target missing: {target} (resolved: {full_target}) "
                                       f"from {rp}")
                except Exception as e:
                    record('WARN', f"Could not check targets in {rp}: {e}")

            # 5. Residual Markdown patterns
            if 'word/document.xml' in names:
                doc = ET.parse(zf.open('word/document.xml')).getroot()
                found_md = False
                for t in doc.iter(f'{{{W}}}t'):
                    if t.text and re.search(r'。#\s*\d', t.text):
                        record('FAIL', f"Residual md: '...{t.text.strip()[-40:]}'")
                        found_md = True
                if not found_md:
                    record('PASS', "No residual markdown patterns in document.xml")

            # 6. Style existence
            if 'word/styles.xml' in names:
                styles = ET.parse(zf.open('word/styles.xml')).getroot()
                for hid in ['Heading1', 'Heading2', 'Heading3']:
                    found = any(
                        s.tag == f'{{{W}}}style' and s.get(f'{{{W}}}styleId') == hid
                        for s in styles
                    )
                    record('PASS' if found else 'FAIL', f"Style: {hid} {'found' if found else 'MISSING'}")

            # 7. Paragraph count
            if 'word/document.xml' in names:
                doc = ET.parse(zf.open('word/document.xml')).getroot()
                body = doc.find(f'{{{W}}}body')
                if body is not None:
                    n_paras = len(list(body.iter(f'{{{W}}}p')))
                    if n_paras > 0:
                        record('PASS', f"Paragraphs: {n_paras}")
                    else:
                        record('FAIL', "No paragraphs found in document!")
                else:
                    record('FAIL', "No body found in document.xml")

            # 8. Mandatory LibreOffice PDF test
            try:
                r = subprocess.run(
                    ['soffice', '--headless', '--convert-to', 'pdf',
                     '--outdir', tempfile.gettempdir(), docx_path],
                    capture_output=True, text=True, timeout=120
                )
                if r.returncode == 0:
                    record('PASS', "LibreOffice PDF conversion ok")
                else:
                    record('FAIL', f"soffice conversion failed: {r.stderr.strip()[-200:]}")
            except FileNotFoundError:
                record('FAIL', "soffice not installed -- LibreOffice is required for validation")
            except subprocess.TimeoutExpired:
                record('FAIL', "soffice timed out after 120s")

    except Exception as e:
        record('FAIL', f"Failed to open/parse DOCX: {e}")
        import traceback
        traceback.print_exc()

    # Summary
    n_pass = len(results['PASS'])
    n_fail = len(results['FAIL'])
    n_warn = len(results['WARN'])
    print(f"\n  SUMMARY: {n_pass} PASS, {n_fail} FAIL, {n_warn} WARN")
    return n_fail == 0


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 validate_docx.py <docx_path>")
        sys.exit(1)
    ok = validate(sys.argv[1])
    print("  RESULT: VALID" if ok else "  RESULT: INVALID")
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
