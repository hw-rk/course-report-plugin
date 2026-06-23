#!/usr/bin/env python3
"""Verify DOCX styles against academic formatting target specification.

Usage: python3 verify_styles.py <docx_path>

Checks Normal, Heading1, Heading2, Heading3 styles for:
  - Font names (eastAsia, ascii, hAnsi, cs)
  - Font sizes (sz, szCs)
  - Spacing (before, after, line)
  - Indentation (firstLine)
  - Alignment (jc)
  - Bold

Also checks document.xml for residual Markdown heading patterns.
Also validates table formatting: three-line borders, header cell bottom borders,
no forbidden vertical/horizontal grid lines, no side borders.
Exits non-zero on any failed check.
"""
import sys, os, zipfile, tempfile, shutil, re
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

TARGET_SPECS = {
    'Normal': {
        'eastAsia': 'SimSun', 'ascii': 'Times New Roman',
        'hAnsi': 'Times New Roman', 'cs': 'Times New Roman',
        'sz': 24, 'szCs': 24,
        'line': 360, 'firstLine': 480, 'before': 0, 'after': 0,
        'jc': 'both', 'bold': False,
    },
    'Heading1': {
        'eastAsia': 'SimHei', 'ascii': 'Times New Roman',
        'hAnsi': 'Times New Roman', 'cs': 'Times New Roman',
        'sz': 28, 'szCs': 28,
        'line': 360, 'firstLine': 0, 'before': 240, 'after': 120,
        'jc': 'left', 'bold': True,
    },
    'Heading2': {
        'eastAsia': 'SimHei', 'ascii': 'Times New Roman',
        'hAnsi': 'Times New Roman', 'cs': 'Times New Roman',
        'sz': 24, 'szCs': 24,
        'line': 360, 'firstLine': 0, 'before': 120, 'after': 60,
        'jc': 'left', 'bold': True,
    },
    'Heading3': {
        'eastAsia': 'SimHei', 'ascii': 'Times New Roman',
        'hAnsi': 'Times New Roman', 'cs': 'Times New Roman',
        'sz': 24, 'szCs': 24,
        'line': 360, 'firstLine': 0, 'before': 120, 'after': 0,
        'jc': 'left', 'bold': True,
    },
    'BodyText': {
        'eastAsia': 'SimSun', 'ascii': 'Times New Roman',
        'hAnsi': 'Times New Roman', 'cs': 'Times New Roman',
        'sz': 24, 'szCs': 24,
        'line': 360, 'firstLine': 480, 'before': 0, 'after': 0,
        'jc': 'both', 'bold': False,
    },
}


def check(condition, message, errors):
    """Record a PASS/FAIL check."""
    if condition:
        print(f"  PASS: {message}")
    else:
        print(f"  FAIL: {message}")
        errors.append(message)


def verify_tables(doc_path, errors):
    """Verify three-line table formatting in document.xml.

    Checks:
      - tblBorders exists with top/bottom = single sz=12
      - No valid left/right/insideV/insideH borders
      - First row cells have bottom border = single sz=8
      - Data row cells with bottom borders trigger WARN
    """
    if not os.path.exists(doc_path):
        return

    tree = ET.parse(doc_path)
    root = tree.getroot()
    tables = list(root.iter(f'{W}tbl'))

    if not tables:
        print(f"  PASS: No tables to check")
        return

    for tbl_idx, tbl in enumerate(tables):
        tblPr = tbl.find(f'{W}tblPr')
        if tblPr is None:
            print(f"  FAIL: Table {tbl_idx+1}: no tblPr element")
            errors.append(f"Table {tbl_idx+1}: tblPr missing")
            continue

        borders = tblPr.find(f'{W}tblBorders')
        if borders is None:
            print(f"  FAIL: Table {tbl_idx+1}: no tblBorders")
            errors.append(f"Table {tbl_idx+1}: tblBorders missing")
            continue

        # Top border must be single sz=12
        top = borders.find(f'{W}top')
        if top is not None and top.get(f'{W}val', '') != 'nil':
            top_val = top.get(f'{W}val', '')
            top_sz = top.get(f'{W}sz', '')
            ok = (top_val == 'single' and top_sz == '12')
            if ok:
                print(f"  PASS: Table {tbl_idx+1}: top border = single sz=12")
            else:
                print(f"  FAIL: Table {tbl_idx+1}: top border val='{top_val}' sz='{top_sz}' (expected single, 12)")
                errors.append(f"Table {tbl_idx+1}: top border wrong")

        # Bottom border must be single sz=12
        bottom = borders.find(f'{W}bottom')
        if bottom is not None and bottom.get(f'{W}val', '') != 'nil':
            bottom_val = bottom.get(f'{W}val', '')
            bottom_sz = bottom.get(f'{W}sz', '')
            ok = (bottom_val == 'single' and bottom_sz == '12')
            if ok:
                print(f"  PASS: Table {tbl_idx+1}: bottom border = single sz=12")
            else:
                print(f"  FAIL: Table {tbl_idx+1}: bottom border val='{bottom_val}' sz='{bottom_sz}'")
                errors.append(f"Table {tbl_idx+1}: bottom border wrong")

        # Side borders (left/right) must be nil or absent
        for side in ('left', 'right'):
            el = borders.find(f'{W}{side}')
            if el is not None:
                val = el.get(f'{W}val', '')
                if val not in ('nil', 'none', ''):
                    print(f"  FAIL: Table {tbl_idx+1}: {side} border is '{val}' (must be nil)")
                    errors.append(f"Table {tbl_idx+1}: {side} border should be nil")
                else:
                    print(f"  PASS: Table {tbl_idx+1}: {side} border = nil")

        # insideV must be nil or absent
        insideV = borders.find(f'{W}insideV')
        if insideV is not None:
            val = insideV.get(f'{W}val', '')
            if val not in ('nil', 'none', ''):
                print(f"  FAIL: Table {tbl_idx+1}: insideV border is '{val}' (must be nil)")
                errors.append(f"Table {tbl_idx+1}: insideV border should be nil")
            else:
                print(f"  PASS: Table {tbl_idx+1}: insideV border = nil")

        # insideH must be nil or absent
        insideH = borders.find(f'{W}insideH')
        if insideH is not None:
            val = insideH.get(f'{W}val', '')
            if val not in ('nil', 'none', ''):
                print(f"  FAIL: Table {tbl_idx+1}: insideH border is '{val}' (must be nil)")
                errors.append(f"Table {tbl_idx+1}: insideH border should be nil")
            else:
                print(f"  PASS: Table {tbl_idx+1}: insideH border = nil")

        # Check first-row cells for bottom border
        rows = tbl.findall(f'{W}tr')
        if rows:
            first_row_cells = rows[0].findall(f'{W}tc')
            first_row_hdr_border = False
            for cell in first_row_cells:
                tcPr = cell.find(f'{W}tcPr')
                if tcPr is not None:
                    tcBorders = tcPr.find(f'{W}tcBorders')
                    if tcBorders is not None:
                        cb = tcBorders.find(f'{W}bottom')
                        if cb is not None:
                            cb_val = cb.get(f'{W}val', '')
                            cb_sz = cb.get(f'{W}sz', '')
                            if cb_val == 'single':
                                first_row_hdr_border = True
                                if cb_sz == '8':
                                    print(f"  PASS: Table {tbl_idx+1}: header row bottom border = single sz=8")
                                else:
                                    print(f"  WARN: Table {tbl_idx+1}: header row bottom border sz={cb_sz} (expected 8)")
                                break
            if not first_row_hdr_border:
                print(f"  FAIL: Table {tbl_idx+1}: header row missing bottom border")
                errors.append(f"Table {tbl_idx+1}: header row bottom border missing")

            # Check data rows for forbidden bottom borders
            for row_idx, row in enumerate(rows[1:], start=2):
                for cell in row.findall(f'{W}tc'):
                    tcPr = cell.find(f'{W}tcPr')
                    if tcPr is not None:
                        tcBorders = tcPr.find(f'{W}tcBorders')
                        if tcBorders is not None:
                            cb = tcBorders.find(f'{W}bottom')
                            if cb is not None and cb.get(f'{W}val', '') == 'single':
                                print(f"  WARN: Table {tbl_idx+1}, row {row_idx}: data row has bottom border")

    print(f"  PASS: Table formatting check complete ({len(tables)} tables)")


def validate(docx_path):
    """Verify styles in a DOCX file against the target specification."""
    tmpdir = tempfile.mkdtemp()
    errors = []
    try:
        with zipfile.ZipFile(docx_path, 'r') as zf:
            zf.extractall(tmpdir)

        styles_path = os.path.join(tmpdir, 'word', 'styles.xml')
        doc_path = os.path.join(tmpdir, 'word', 'document.xml')

        # Check styles.xml
        if not os.path.exists(styles_path):
            check(False, "word/styles.xml not found in DOCX", errors)
            return False

        styles_tree = ET.parse(styles_path)
        styles_root = styles_tree.getroot()

        def find_style(sid):
            for el in styles_root:
                if el.tag == f'{W}style' and el.get(f'{W}styleId') == sid:
                    return el
            return None

        for sid, spec in TARGET_SPECS.items():
            style = find_style(sid)
            check(style is not None, f"{sid}: style exists in styles.xml", errors)
            if style is None:
                continue

            rPr = style.find(f'{W}rPr')
            pPr = style.find(f'{W}pPr')

            # Check rFonts
            if rPr is not None:
                fonts = rPr.find(f'{W}rFonts')
                if fonts is not None:
                    for key in ['eastAsia', 'ascii', 'hAnsi', 'cs']:
                        actual_val = fonts.get(f'{W}{key}', '')
                        expected_val = spec[key]
                        check(actual_val == expected_val,
                              f"{sid}: rFonts.{key}='{actual_val}' == '{expected_val}'",
                              errors)
                else:
                    check(False, f"{sid}: rFonts element missing", errors)

                # Check sz and szCs
                for sz_key in ['sz', 'szCs']:
                    sz_el = rPr.find(f'{W}{sz_key}')
                    expected_sz = str(spec[sz_key])
                    if sz_el is not None:
                        actual_sz = sz_el.get(f'{W}val', '')
                        check(actual_sz == expected_sz,
                              f"{sid}: {sz_key}={actual_sz} == {expected_sz}", errors)
                    else:
                        check(False, f"{sid}: {sz_key} element missing", errors)

                # Check bold
                has_bold = rPr.find(f'{W}b') is not None
                check(has_bold == spec['bold'],
                      f"{sid}: bold={has_bold} == {spec['bold']}", errors)
            else:
                check(False, f"{sid}: rPr element missing", errors)

            # Check pPr
            if pPr is not None:
                # Check spacing
                spacing = pPr.find(f'{W}spacing')
                if spacing is not None:
                    for key in ['before', 'after', 'line']:
                        actual_val = spacing.get(f'{W}{key}', '')
                        expected_val = str(spec[key])
                        check(actual_val == expected_val,
                              f"{sid}: spacing.{key}={actual_val} == {expected_val}",
                              errors)
                else:
                    check(False, f"{sid}: spacing element missing", errors)

                # Check indentation
                ind = pPr.find(f'{W}ind')
                if ind is not None:
                    actual_fl = ind.get(f'{W}firstLine', '0')
                    check(actual_fl == str(spec['firstLine']),
                          f"{sid}: firstLine={actual_fl} == {spec['firstLine']}", errors)
                else:
                    check(spec['firstLine'] == 0,
                          f"{sid}: ind element missing (expected firstLine=0)", errors)

                # Check alignment
                jc = pPr.find(f'{W}jc')
                if jc is not None:
                    actual_jc = jc.get(f'{W}val', '')
                    check(actual_jc == spec['jc'],
                          f"{sid}: jc='{actual_jc}' == '{spec['jc']}'", errors)
                else:
                    check(False, f"{sid}: jc element missing", errors)
            else:
                check(False, f"{sid}: pPr element missing", errors)

        # Check document.xml for residual Markdown patterns
        if os.path.exists(doc_path):
            doc_tree = ET.parse(doc_path)
            found_md = False
            for t in doc_tree.iter(f'{W}t'):
                if t.text and re.search(r'。#\s*\d', t.text):
                    check(False, f"Residual md in document: '...{t.text.strip()[-40:]}'",
                          errors)
                    found_md = True
            if not found_md:
                check(True, "No residual markdown in document.xml", errors)
        else:
            check(False, "word/document.xml not found", errors)

        # Check table formatting (three-line style)
        if os.path.exists(doc_path):
            verify_tables(doc_path, errors)

        n = len(errors)
        print(f"\n  {'FAIL' if n else 'PASS'}: {n} style check error(s)")
        return n == 0

    finally:
        shutil.rmtree(tmpdir)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 verify_styles.py <docx_path>")
        sys.exit(1)
    if not os.path.exists(sys.argv[1]):
        print(f"Error: file not found: {sys.argv[1]}")
        sys.exit(1)
    ok = validate(sys.argv[1])
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
