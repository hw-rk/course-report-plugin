#!/usr/bin/env python3
"""Patch Pandoc-generated DOCX with GB/T 7713.2 Chinese academic formatting + page numbers."""
import xml.etree.ElementTree as ET
import sys, os, shutil, zipfile, tempfile, re

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
}
ET.register_namespace('w', NS['w'])
ET.register_namespace('r', NS['r'])

def find_style(root, style_id):
    for el in root:
        if el.tag == f'{{{NS["w"]}}}style' and el.get(f'{{{NS["w"]}}}styleId') == style_id:
            return el
    return None

def ensure_w_pr(el):
    pPr = el.find(f'{{{NS["w"]}}}pPr')
    if pPr is None:
        pPr = ET.SubElement(el, f'{{{NS["w"]}}}pPr')
    return pPr

def ensure_w_rPr(el):
    rPr = el.find(f'{{{NS["w"]}}}rPr')
    if rPr is None:
        rPr = ET.SubElement(el, f'{{{NS["w"]}}}rPr')
    return rPr

def set_spacing(pPr, before=None, after=None, line=None):
    spacing = pPr.find(f'{{{NS["w"]}}}spacing')
    if spacing is None:
        spacing = ET.SubElement(pPr, f'{{{NS["w"]}}}spacing')
    if before is not None:
        spacing.set(f'{{{NS["w"]}}}before', str(before))
    if after is not None:
        spacing.set(f'{{{NS["w"]}}}after', str(after))
    if line is not None:
        spacing.set(f'{{{NS["w"]}}}line', str(line))
        spacing.set(f'{{{NS["w"]}}}lineRule', 'auto')

def set_font(rPr, eastAsia='SimSun', ascii='Times New Roman', hAnsi=None, cs=None):
    """Set rFonts on rPr. East-Asian and Western fonts set independently."""
    if hAnsi is None:
        hAnsi = ascii
    if cs is None:
        cs = ascii
    fonts = rPr.find(f'{{{NS["w"]}}}rFonts')
    if fonts is None:
        fonts = ET.SubElement(rPr, f'{{{NS["w"]}}}rFonts')
    fonts.set(f'{{{NS["w"]}}}ascii', ascii)
    fonts.set(f'{{{NS["w"]}}}eastAsia', eastAsia)
    fonts.set(f'{{{NS["w"]}}}hAnsi', hAnsi)
    fonts.set(f'{{{NS["w"]}}}cs', cs)

def set_size(rPr, half_pts):
    sz = rPr.find(f'{{{NS["w"]}}}sz')
    if sz is None:
        sz = ET.SubElement(rPr, f'{{{NS["w"]}}}sz')
    sz.set(f'{{{NS["w"]}}}val', str(half_pts))
    sz_cs = rPr.find(f'{{{NS["w"]}}}szCs')
    if sz_cs is None:
        sz_cs = ET.SubElement(rPr, f'{{{NS["w"]}}}szCs')
    sz_cs.set(f'{{{NS["w"]}}}val', str(half_pts))

def set_bold(rPr):
    b = rPr.find(f'{{{NS["w"]}}}b')
    if b is None:
        b = ET.SubElement(rPr, f'{{{NS["w"]}}}b')

def set_indent(pPr, firstLine=None):
    ind = pPr.find(f'{{{NS["w"]}}}ind')
    if ind is None:
        ind = ET.SubElement(pPr, f'{{{NS["w"]}}}ind')
    if firstLine is not None:
        ind.set(f'{{{NS["w"]}}}firstLine', str(firstLine))

def set_alignment(pPr, jc_val):
    jc = pPr.find(f'{{{NS["w"]}}}jc')
    if jc is None:
        jc = ET.SubElement(pPr, f'{{{NS["w"]}}}jc')
    jc.set(f'{{{NS["w"]}}}val', jc_val)

def remove_element(el, tag):
    child = el.find(f'{{{NS["w"]}}}' + tag)
    if child is not None:
        el.remove(child)

# ====== PHASE 1: PATCH STYLES ======
def patch_styles_xml(src_path):
    tree = ET.parse(src_path)
    root = tree.getroot()

    # --- 1. docDefaults: font → SimSun 五号 10.5pt ---
    doc_defaults = root.find(f'{{{NS["w"]}}}docDefaults')
    if doc_defaults is not None:
        rPr_default = doc_defaults.find(f'.//{{{NS["w"]}}}rPrDefault/{{{NS["w"]}}}rPr')
        if rPr_default is not None:
            set_font(rPr_default, eastAsia='SimSun', ascii='Times New Roman')
            set_size(rPr_default, 24)  # 小四号 12pt
            for lang in rPr_default.findall(f'{{{NS["w"]}}}lang'):
                rPr_default.remove(lang)

        pPr_default = doc_defaults.find(f'.//{{{NS["w"]}}}pPrDefault/{{{NS["w"]}}}pPr')
        if pPr_default is not None:
            set_spacing(pPr_default, before=0, after=0, line=360)

    # --- 2. Normal style ---
    normal = find_style(root, 'Normal')
    if normal is not None:
        pPr = ensure_w_pr(normal)
        set_spacing(pPr, before=0, after=0, line=360)
        set_indent(pPr, firstLine=480)  # 2 chars @ 12pt = 480 twips
        set_alignment(pPr, 'both')
        rPr = ensure_w_rPr(normal)
        set_font(rPr, eastAsia='SimSun', ascii='Times New Roman')
        set_size(rPr, 24)  # 小四号 12pt

    # --- 3. BodyText ---
    body = find_style(root, 'BodyText')
    if body is not None:
        pPr = ensure_w_pr(body)
        set_spacing(pPr, before=0, after=0, line=360)
        set_indent(pPr, firstLine=480)
        set_alignment(pPr, 'both')
        rPr = ensure_w_rPr(body)
        set_font(rPr, eastAsia='SimSun', ascii='Times New Roman')
        set_size(rPr, 24)  # 小四号 12pt

    # --- 4. FirstParagraph ---
    fp = find_style(root, 'FirstParagraph')
    if fp is not None:
        pPr = ensure_w_pr(fp)
        set_spacing(pPr, before=0, after=0, line=360)
        set_indent(pPr, firstLine=480)
        set_alignment(pPr, 'both')
        rPr = ensure_w_rPr(fp)
        set_font(rPr, eastAsia='SimSun', ascii='Times New Roman')
        set_size(rPr, 24)  # 小四号 12pt

    # --- 5. Title: 小二号黑体 18pt 居中 ---
    title = find_style(root, 'Title')
    if title is not None:
        pPr = ensure_w_pr(title)
        set_spacing(pPr, before=360, after=240, line=360)
        set_indent(pPr, firstLine=0)
        set_alignment(pPr, 'center')
        rPr = ensure_w_rPr(title)
        set_font(rPr, eastAsia='SimHei', ascii='Times New Roman')
        set_size(rPr, 36)  # 小二号 18pt
        remove_element(rPr, 'color')
        set_bold(rPr)

    # --- 6. Headings: GB/T 7713.2 ---
    for hid, hsize, hbefore, hafter, outline_lvl in [
        ('Heading1', 28, 240, 120, 0),   # 14pt (三号)
        ('Heading2', 24, 120, 60, 1),    # 12pt (小四号)
        ('Heading3', 24, 120, 0, 2),     # 12pt (小四号)
    ]:
        style = find_style(root, hid)
        if style is not None:
            pPr = ensure_w_pr(style)
            set_spacing(pPr, before=hbefore, after=hafter, line=360)
            set_indent(pPr, firstLine=0)
            set_alignment(pPr, 'left')
            outline = pPr.find(f'{{{NS["w"]}}}outlineLvl')
            if outline is None:
                outline = ET.SubElement(pPr, f'{{{NS["w"]}}}outlineLvl')
            outline.set(f'{{{NS["w"]}}}val', str(outline_lvl))
            rPr = ensure_w_rPr(style)
            set_font(rPr, eastAsia='SimHei', ascii='Times New Roman')
            set_size(rPr, hsize)
            set_bold(rPr)
            remove_element(rPr, 'color')

    # --- 7. Compact (参考文献条目): 小五号 9pt 悬挂缩进 ---
    compact = find_style(root, 'Compact')
    if compact is not None:
        pPr = ensure_w_pr(compact)
        set_spacing(pPr, before=0, after=60)
        set_indent(pPr, firstLine=0)
        ind = pPr.find(f'{{{NS["w"]}}}ind')
        ind.set(f'{{{NS["w"]}}}left', '420')
        ind.set(f'{{{NS["w"]}}}hanging', '420')
        rPr = ensure_w_rPr(compact)
        set_font(rPr, eastAsia='SimSun', ascii='Times New Roman')
        set_size(rPr, 18)  # 小五号 9pt

    tree.write(src_path, xml_declaration=True, encoding='utf-8')
    print(f"Patched {src_path}: Chinese academic formatting applied.")
    print("  Title: SimHei 18pt (小二号)")
    print("  Body: SimSun 12pt (小四号) 1.5x line, indent 2 char")
    print("  Heading1: SimHei 14pt bold left-aligned")
    print("  Heading2/3: SimHei 12pt bold left-aligned")
    print("  English/Numbers: Times New Roman")
    print("  References: SimSun 9pt (小五号)")


# ====== PHASE 2: ADD PAGE NUMBERS ======
def add_page_numbers(docx_path):
    """Inject centered page number footer into DOCX."""
    tmpdir = tempfile.mkdtemp()
    try:
        # Unpack
        with zipfile.ZipFile(docx_path, 'r') as zf:
            zf.extractall(tmpdir)

        # Create footer2.xml with centered page number
        footer_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas"
       xmlns:mo="http://schemas.microsoft.com/office/mac/office/2008/main"
       xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
       xmlns:mv="urn:schemas-microsoft-com:mac:vml"
       xmlns:o="urn:schemas-microsoft-com:office:office"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"
       xmlns:v="urn:schemas-microsoft-com:vml"
       xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
       xmlns:w10="urn:schemas-microsoft-com:office:word"
       xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
       xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml"
       xmlns:sl="http://schemas.openxmlformats.org/schemaLibrary/2006/main">
  <w:p>
    <w:pPr>
      <w:jc w:val="center"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:eastAsia="SimSun" w:hAnsi="Times New Roman"/>
        <w:sz w:val="18"/>
        <w:szCs w:val="18"/>
      </w:rPr>
      <w:fldChar w:fldCharType="begin"/>
    </w:r>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:eastAsia="SimSun" w:hAnsi="Times New Roman"/>
        <w:sz w:val="18"/>
        <w:szCs w:val="18"/>
      </w:rPr>
      <w:instrText xml:space="preserve"> PAGE </w:instrText>
    </w:r>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:eastAsia="SimSun" w:hAnsi="Times New Roman"/>
        <w:sz w:val="18"/>
        <w:szCs w:val="18"/>
      </w:rPr>
      <w:fldChar w:fldCharType="end"/>
    </w:r>
  </w:p>
</w:ftr>'''
        os.makedirs(os.path.join(tmpdir, 'word'), exist_ok=True)
        with open(os.path.join(tmpdir, 'word', 'footer2.xml'), 'w', encoding='utf-8') as f:
            f.write(footer_xml)

        # Add footer relationship to word/_rels/document.xml.rels
        rels_path = os.path.join(tmpdir, 'word', '_rels', 'document.xml.rels')
        ET.register_namespace('', 'http://schemas.openxmlformats.org/package/2006/relationships')
        rels_tree = ET.parse(rels_path)
        rels_root = rels_tree.getroot()
        RELS_NS = 'http://schemas.openxmlformats.org/package/2006/relationships'
        # Check if footer relation already exists
        has_footer = False
        for rel in rels_root:
            if rel.get('Type', '').endswith('/footer'):
                has_footer = True
                break
        if not has_footer:
            # Find max rId
            max_id = 0
            for rel in rels_root:
                rid = rel.get('Id', 'rId0')
                num = int(rid.replace('rId', ''))
                max_id = max(max_id, num)
            new_rid = f'rId{max_id + 1}'
            footer_rel = ET.SubElement(rels_root, f'{{{RELS_NS}}}Relationship')
            footer_rel.set('Id', new_rid)
            footer_rel.set('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer')
            footer_rel.set('Target', 'footer2.xml')
            ET.indent(rels_tree, space='  ')
            rels_tree.write(rels_path, xml_declaration=True, encoding='utf-8')

        # Add footer reference to document.xml's sectPr
        doc_path = os.path.join(tmpdir, 'word', 'document.xml')
        # Re-register w namespace
        ET.register_namespace('w', NS['w'])
        ET.register_namespace('r', NS['r'])
        doc_tree = ET.parse(doc_path)
        doc_root = doc_tree.getroot()
        body = doc_root.find(f'{{{NS["w"]}}}body')
        if body is not None:
            sectPr = body.find(f'{{{NS["w"]}}}sectPr')
            if sectPr is not None:
                # Check for existing footerReference
                existing = sectPr.findall(f'{{{NS["w"]}}}footerReference')
                if not existing:
                    # We need the rId. Look up from rels
                    footer_ref = ET.SubElement(sectPr, f'{{{NS["w"]}}}footerReference')
                    footer_ref.set(f'{{{NS["w"]}}}type', 'default')
                    footer_ref.set(f'{{{NS["r"]}}}id', new_rid)
                    ET.indent(doc_tree, space='  ')
                    doc_tree.write(doc_path, xml_declaration=True, encoding='utf-8')

        # Add footer content type to [Content_Types].xml if needed
        ct_path = os.path.join(tmpdir, '[Content_Types].xml')
        ct_tree = ET.parse(ct_path)
        ct_root = ct_tree.getroot()
        CT_NS = 'http://schemas.openxmlformats.org/package/2006/content-types'
        has_footer_ct = False
        for el in ct_root:
            if el.get('PartName', '') == '/word/footer2.xml':
                has_footer_ct = True
                break
        if not has_footer_ct:
            override = ET.SubElement(ct_root, f'{{{CT_NS}}}Override')
            override.set('PartName', '/word/footer2.xml')
            override.set('ContentType', 'application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml')
            ET.indent(ct_tree, space='  ')
            ct_tree.write(ct_path, xml_declaration=True, encoding='utf-8')

        # Repack
        os.remove(docx_path)
        with zipfile.ZipFile(docx_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root_dir, dirs, files in os.walk(tmpdir):
                for fname in files:
                    fpath = os.path.join(root_dir, fname)
                    arcname = os.path.relpath(fpath, tmpdir)
                    zf.write(fpath, arcname)

        print(f"Added page number footer to {docx_path}")

    finally:
        shutil.rmtree(tmpdir)


# ====== PHASE 3: PATCH DOCUMENT.XML (equation numbers + title line break) ======
def patch_document_xml(doc_path):
    """Right-align equation number paragraphs and fix title line break."""
    tree = ET.parse(doc_path)
    root = tree.getroot()
    W = NS['w']
    R = NS['r']
    body = root.find(f'{{{W}}}body')
    if body is None:
        return

    import re
    eq_pattern = re.compile(r'^\(\d+\)$')

    for para in body.iter(f'{{{W}}}p'):
        # Collect text from all t elements
        texts = []
        for t in para.iter(f'{{{W}}}t'):
            if t.text:
                texts.append(t.text)
        full_text = ''.join(texts).strip()

        # --- Right-align equation number paragraphs ---
        if eq_pattern.match(full_text):
            pPr = para.find(f'{{{W}}}pPr')
            if pPr is None:
                pPr = ET.Element(f'{{{W}}}pPr')
                para.insert(0, pPr)
            jc = pPr.find(f'{{{W}}}jc')
            if jc is None:
                jc = ET.SubElement(pPr, f'{{{W}}}jc')
            jc.set(f'{{{W}}}val', 'right')

        # --- Fix title line break ---
        pPr = para.find(f'{{{W}}}pPr')
        if pPr is not None:
            pStyle = pPr.find(f'{{{W}}}pStyle')
            if pStyle is not None and pStyle.get(f'{{{W}}}val') == 'Title':
                # Collect full title text and all w:rPr from existing runs
                full_title = ''
                saved_rPr = None
                for r in para.findall(f'{{{W}}}r'):
                    t = r.find(f'{{{W}}}t')
                    if t is not None and t.text:
                        full_title += t.text
                    if saved_rPr is None:
                        saved_rPr = r.find(f'{{{W}}}rPr')

                # Check if this is the long title that needs a line break
                if '计算光学测量技术新发展' in full_title or '计算光学测量' in full_title:
                    # Remove all existing run children (but keep pPr)
                    for r in list(para.findall(f'{{{W}}}r')):
                        para.remove(r)

                    # Create new runs: "面向机器人应用的机器视觉与计算光学测量" + br + "技术新发展"
                    part1 = '面向机器人应用的机器视觉与计算光学测量'
                    part2 = '技术新发展'

                    # Run 1: first part
                    r1 = ET.SubElement(para, f'{{{W}}}r')
                    if saved_rPr is not None:
                        r1.append(saved_rPr)  # Copy formatting
                    t1 = ET.SubElement(r1, f'{{{W}}}t')
                    t1.text = part1
                    t1.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')

                    # Run 2: line break
                    r2 = ET.SubElement(para, f'{{{W}}}r')
                    ET.SubElement(r2, f'{{{W}}}br')

                    # Run 3: second part
                    r3 = ET.SubElement(para, f'{{{W}}}r')
                    if saved_rPr is not None:
                        # Deep copy rPr
                        rPr_copy = ET.fromstring(ET.tostring(saved_rPr))
                        r3.append(rPr_copy)
                    t3 = ET.SubElement(r3, f'{{{W}}}t')
                    t3.text = part2
                    t3.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')

    tree.write(doc_path, xml_declaration=True, encoding='utf-8')
    print("Patched document.xml: equation numbers right-aligned, title line break fixed")


# ====== PHASE 4: INJECT TOC + PAGE BREAKS ======
def inject_toc_and_page_breaks(doc_path):
    """Inject SDT-based auto-TOC between abstract/keywords and body."""
    tree = ET.parse(doc_path)
    root = tree.getroot()
    W = NS['w']
    XML_NS = 'http://www.w3.org/XML/1998/namespace'

    def make_page_break():
        p = ET.Element(f'{{{W}}}p')
        r = ET.SubElement(p, f'{{{W}}}r')
        ET.SubElement(r, f'{{{W}}}br', {f'{{{W}}}type': 'page'})
        return p

    def make_sdt_toc():
        """Create an SDT-wrapped TOC field that Word auto-computes."""
        sdt = ET.Element(f'{{{W}}}sdt')

        # sdtPr: identifies this as a Table of Contents
        sdtPr = ET.SubElement(sdt, f'{{{W}}}sdtPr')
        docPartObj = ET.SubElement(sdtPr, f'{{{W}}}docPartObj')
        ET.SubElement(docPartObj, f'{{{W}}}docPartGallery', {f'{{{W}}}val': 'Table of Contents'})
        ET.SubElement(docPartObj, f'{{{W}}}docPartUnique')

        # sdtContent: the actual TOC content
        sdtContent = ET.SubElement(sdt, f'{{{W}}}sdtContent')

        # TOC heading paragraph
        toc_heading = ET.SubElement(sdtContent, f'{{{W}}}p')
        toc_pPr = ET.SubElement(toc_heading, f'{{{W}}}pPr')
        ET.SubElement(toc_pPr, f'{{{W}}}jc', {f'{{{W}}}val': 'center'})
        toc_rPr = ET.SubElement(toc_heading, f'{{{W}}}rPr')
        ET.SubElement(toc_rPr, f'{{{W}}}rFonts', {
            f'{{{W}}}ascii': 'SimHei', f'{{{W}}}eastAsia': 'SimHei',
            f'{{{W}}}hAnsi': 'SimHei', f'{{{W}}}cs': 'SimHei'
        })
        ET.SubElement(toc_rPr, f'{{{W}}}b')
        ET.SubElement(toc_rPr, f'{{{W}}}sz', {f'{{{W}}}val': '32'})  # 三号 16pt
        ET.SubElement(toc_rPr, f'{{{W}}}szCs', {f'{{{W}}}val': '32'})
        toc_r = ET.SubElement(toc_heading, f'{{{W}}}r')
        toc_t = ET.SubElement(toc_r, f'{{{W}}}t', {f'{{{XML_NS}}}space': 'preserve'})
        toc_t.text = '目录'

        # TOC field paragraph
        toc_field = ET.SubElement(sdtContent, f'{{{W}}}p')
        # Begin
        r1 = ET.SubElement(toc_field, f'{{{W}}}r')
        ET.SubElement(r1, f'{{{W}}}fldChar', {f'{{{W}}}fldCharType': 'begin'})
        # InstrText: TOC levels 1-2, hyperlinks, hidden, update
        r2 = ET.SubElement(toc_field, f'{{{W}}}r')
        ET.SubElement(r2, f'{{{W}}}instrText', {f'{{{XML_NS}}}space': 'preserve'}).text = ' TOC \\o "1-2" \\h \\z \\u '
        # Separate
        r3 = ET.SubElement(toc_field, f'{{{W}}}r')
        ET.SubElement(r3, f'{{{W}}}fldChar', {f'{{{W}}}fldCharType': 'separate'})
        # Instruction text
        r4 = ET.SubElement(toc_field, f'{{{W}}}r')
        r4_rPr = ET.SubElement(r4, f'{{{W}}}rPr')
        ET.SubElement(r4_rPr, f'{{{W}}}sz', {f'{{{W}}}val': '18'})
        ET.SubElement(r4_rPr, f'{{{W}}}szCs', {f'{{{W}}}val': '18'})
        ET.SubElement(r4_rPr, f'{{{W}}}color', {f'{{{W}}}val': '808080'})
        ET.SubElement(r4, f'{{{W}}}t', {f'{{{XML_NS}}}space': 'preserve'}).text = '（在 Word 中右键此处 → 更新域 → 更新整个目录）'
        # End
        r5 = ET.SubElement(toc_field, f'{{{W}}}r')
        ET.SubElement(r5, f'{{{W}}}fldChar', {f'{{{W}}}fldCharType': 'end'})

        return sdt

    body = root.find(f'{{{W}}}body')
    if body is None:
        return

    all_paras = list(body.iter(f'{{{W}}}p'))

    # Find keyword paragraph and "1 引言" paragraph
    keyword_para = None
    intro_idx = None
    for i, para in enumerate(all_paras):
        texts = [t.text for t in para.iter(f'{{{W}}}t') if t.text]
        line = ''.join(texts)
        pPr = para.find(f'{{{W}}}pPr')
        if pPr is not None:
            ps = pPr.find(f'{{{W}}}pStyle')
            if ps is not None and ps.get(f'{{{W}}}val', '') == 'Heading1' and '1 引言' in line:
                intro_idx = i
        if '关键词' in line and keyword_para is None and '1 引言' not in line:
            keyword_para = para

    if intro_idx is None:
        print("WARNING: '1 引言' heading not found, skipping TOC injection")
        return

    # Phase A: Insert page break after keywords
    if keyword_para is not None:
        kw_idx = all_paras.index(keyword_para)
        body.insert(kw_idx + 1, make_page_break())

    # Phase B: Re-find intro after shifts
    all_paras = list(body.iter(f'{{{W}}}p'))
    for i, para in enumerate(all_paras):
        texts = [t.text for t in para.iter(f'{{{W}}}t') if t.text]
        line = ''.join(texts)
        pPr = para.find(f'{{{W}}}pPr')
        if pPr is not None:
            ps = pPr.find(f'{{{W}}}pStyle')
            if ps is not None and ps.get(f'{{{W}}}val', '') == 'Heading1' and '1 引言' in line:
                intro_idx = i
                break

    # Phase C: Insert SDT TOC + page break before intro
    insert_pos = intro_idx
    body.insert(insert_pos, make_sdt_toc())
    body.insert(insert_pos, make_page_break())

    tree.write(doc_path, xml_declaration=True, encoding='utf-8')
    print("Injected SDT TOC page + page breaks")


# ====== PHASE 5: FORMAT TABLES (three-line style + column widths) ======
def format_tables(doc_path):
    """Apply strict three-line (三线表) style to ALL tables.

    Three-line table rules:
      - Top/bottom borders: single, sz=12 (1.5pt), black
      - No left/right/insideV/insideH borders
      - Header row cells: single bottom border sz=8 (0.5pt), black
      - Data rows: no bottom borders
      - Header: bold, centered, SimHei
      - Data: SimSun 10.5pt, first col left-aligned, rest centered
    """
    tree = ET.parse(doc_path)
    root = tree.getroot()
    W = NS['w']

    tables = list(root.iter(f'{{{W}}}tbl'))

    for tbl in tables:
        tblPr = tbl.find(f'{{{W}}}tblPr')
        if tblPr is None:
            tblPr = ET.Element(f'{{{W}}}tblPr')
            tbl.insert(0, tblPr)

        # --- Table width: 100% of text width (9072 DXA) ---
        tblW = tblPr.find(f'{{{W}}}tblW')
        if tblW is None:
            tblW = ET.SubElement(tblPr, f'{{{W}}}tblW')
        tblW.set(f'{{{W}}}w', '9072')
        tblW.set(f'{{{W}}}type', 'dxa')

        # --- Table alignment: center ---
        jc = tblPr.find(f'{{{W}}}jc')
        if jc is None:
            jc = ET.SubElement(tblPr, f'{{{W}}}jc')
        jc.set(f'{{{W}}}val', 'center')

        # --- Strict three-line borders ---
        borders = tblPr.find(f'{{{W}}}tblBorders')
        if borders is not None:
            tblPr.remove(borders)
        borders = ET.SubElement(tblPr, f'{{{W}}}tblBorders')

        # Top: thick (sz=12 = 1.5pt)
        ET.SubElement(borders, f'{{{W}}}top', {
            f'{{{W}}}val': 'single', f'{{{W}}}sz': '12',
            f'{{{W}}}space': '0', f'{{{W}}}color': '000000'
        })
        # Bottom: thick (sz=12 = 1.5pt)
        ET.SubElement(borders, f'{{{W}}}bottom', {
            f'{{{W}}}val': 'single', f'{{{W}}}sz': '12',
            f'{{{W}}}space': '0', f'{{{W}}}color': '000000'
        })
        # No left/right/insideV/insideH borders (Chinese academic style)
        for side in ('left', 'right', 'insideV', 'insideH'):
            ET.SubElement(borders, f'{{{W}}}{side}', {
                f'{{{W}}}val': 'nil', f'{{{W}}}sz': '0',
                f'{{{W}}}space': '0', f'{{{W}}}color': 'auto'
            })

        # --- tblLook: prevent style-level borders from bleeding in ---
        tblLook = tblPr.find(f'{{{W}}}tblLook')
        if tblLook is None:
            tblLook = ET.SubElement(tblPr, f'{{{W}}}tblLook')
        tblLook.set(f'{{{W}}}val', '0000')
        for attr in ('firstRow', 'lastRow', 'firstColumn', 'lastColumn', 'noHBand', 'noVBand'):
            tblLook.set(f'{{{W}}}{attr}', '0')

        # --- Mark first row as table header (repeat on page break) ---
        first_tr = tbl.find(f'{{{W}}}tr')
        if first_tr is not None:
            trPr = first_tr.find(f'{{{W}}}trPr')
            if trPr is None:
                trPr = ET.Element(f'{{{W}}}trPr')
                first_tr.insert(0, trPr)
            tblHeader = trPr.find(f'{{{W}}}tblHeader')
            if tblHeader is None:
                ET.SubElement(trPr, f'{{{W}}}tblHeader')

        # --- Fix each cell ---
        for row_idx, tr in enumerate(tbl.findall(f'{{{W}}}tr')):
            cells = tr.findall(f'{{{W}}}tc')
            is_header = (row_idx == 0)

            for cell_idx, tc in enumerate(cells):
                tcPr = tc.find(f'{{{W}}}tcPr')
                if tcPr is None:
                    tcPr = ET.Element(f'{{{W}}}tcPr')
                    tc.insert(0, tcPr)

                # Vertical center alignment
                vAlign = tcPr.find(f'{{{W}}}vAlign')
                if vAlign is None:
                    vAlign = ET.SubElement(tcPr, f'{{{W}}}vAlign')
                vAlign.set(f'{{{W}}}val', 'center')

                # Cell borders: header row gets bottom border, data rows get none
                tcBorders = tcPr.find(f'{{{W}}}tcBorders')
                if tcBorders is not None:
                    tcPr.remove(tcBorders)
                tcBorders = ET.SubElement(tcPr, f'{{{W}}}tcBorders')

                if is_header:
                    # Header cell: single bottom border (sz=8 = 0.5pt)
                    ET.SubElement(tcBorders, f'{{{W}}}bottom', {
                        f'{{{W}}}val': 'single', f'{{{W}}}sz': '8',
                        f'{{{W}}}space': '0', f'{{{W}}}color': '000000'
                    })
                    # No top/left/right for header cells
                    for side in ('top', 'left', 'right'):
                        ET.SubElement(tcBorders, f'{{{W}}}{side}', {
                            f'{{{W}}}val': 'nil', f'{{{W}}}sz': '0',
                            f'{{{W}}}space': '0', f'{{{W}}}color': 'auto'
                        })
                else:
                    # Data cells: no borders at all
                    for side in ('top', 'left', 'bottom', 'right'):
                        ET.SubElement(tcBorders, f'{{{W}}}{side}', {
                            f'{{{W}}}val': 'nil', f'{{{W}}}sz': '0',
                            f'{{{W}}}space': '0', f'{{{W}}}color': 'auto'
                        })

                # Format paragraphs inside cell
                for p in tc.findall(f'{{{W}}}p'):
                    pPr = p.find(f'{{{W}}}pPr')
                    if pPr is None:
                        pPr = ET.Element(f'{{{W}}}pPr')
                        p.insert(0, pPr)

                    # Cell paragraph spacing: compact
                    sp = pPr.find(f'{{{W}}}spacing')
                    if sp is None:
                        sp = ET.SubElement(pPr, f'{{{W}}}spacing')
                    sp.set(f'{{{W}}}before', '0')
                    sp.set(f'{{{W}}}after', '0')
                    sp.set(f'{{{W}}}line', '280')
                    sp.set(f'{{{W}}}lineRule', 'auto')

                    # Center or left align based on column
                    jc = pPr.find(f'{{{W}}}jc')
                    if jc is None:
                        jc = ET.SubElement(pPr, f'{{{W}}}jc')
                    if cell_idx == 0:
                        jc.set(f'{{{W}}}val', 'left')
                    else:
                        jc.set(f'{{{W}}}val', 'center')

                    for r in p.findall(f'{{{W}}}r'):
                        rPr = r.find(f'{{{W}}}rPr')
                        if rPr is None:
                            rPr = ET.Element(f'{{{W}}}rPr')
                            r.insert(0, rPr)

                        sz = rPr.find(f'{{{W}}}sz')
                        if sz is None:
                            sz = ET.SubElement(rPr, f'{{{W}}}sz')
                        szCs = rPr.find(f'{{{W}}}szCs')
                        if szCs is None:
                            szCs = ET.SubElement(rPr, f'{{{W}}}szCs')

                        if is_header:
                            sz.set(f'{{{W}}}val', '21')  # 五号 10.5pt
                            szCs.set(f'{{{W}}}val', '21')
                            # Bold header
                            b = rPr.find(f'{{{W}}}b')
                            if b is None:
                                ET.SubElement(rPr, f'{{{W}}}b')
                            # Set font to SimHei for header
                            fonts = rPr.find(f'{{{W}}}rFonts')
                            if fonts is None:
                                fonts = ET.SubElement(rPr, f'{{{W}}}rFonts')
                            fonts.set(f'{{{W}}}ascii', 'SimHei')
                            fonts.set(f'{{{W}}}eastAsia', 'SimHei')
                            fonts.set(f'{{{W}}}hAnsi', 'SimHei')
                            fonts.set(f'{{{W}}}cs', 'SimHei')
                        else:
                            sz.set(f'{{{W}}}val', '21')  # 五号 10.5pt
                            szCs.set(f'{{{W}}}val', '21')

    tree.write(doc_path, xml_declaration=True, encoding='utf-8')
    print(f"Formatted {len(tables)} tables: three-line style applied")


# ====== PHASE 7: FIX RUN-LEVEL FONTS (hybrid Chinese/Western) ======
def fix_run_level_fonts(doc_path):
    """Enforce hybrid fonts at run level in document.xml.

    For every w:r that is NOT inside m:oMath or w:hyperlink, set:
      - eastAsia = SimSun (SimHei if paragraph style is Heading1/2/3)
      - ascii   = Times New Roman
      - hAnsi   = Times New Roman
      - cs      = Times New Roman
    This overrides Pandoc-generated run-level font declarations that
    would otherwise break the hybrid Chinese/Western font stack.
    """
    tree = ET.parse(doc_path)
    root = tree.getroot()
    W = NS['w']
    M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
    HYPERLINK_STYLE = 'Hyperlink'

    # Pre-collect run IDs inside math formulas (m:oMath)
    math_run_ids = set()
    for oMath in root.iter(f'{{{M}}}oMath'):
        for el in oMath.iter():
            if el.tag == f'{{{W}}}r':
                math_run_ids.add(id(el))

    # Pre-collect run IDs inside hyperlinks
    hl_run_ids = set()
    for hl in root.iter(f'{{{W}}}hyperlink'):
        for el in hl.iter():
            if el.tag == f'{{{W}}}r':
                hl_run_ids.add(id(el))

    for p in root.iter(f'{{{W}}}p'):
        # Determine paragraph style -> choose east-Asian font
        pPr = p.find(f'{{{W}}}pPr')
        heading_ea = 'SimSun'
        if pPr is not None:
            pStyle = pPr.find(f'{{{W}}}pStyle')
            if pStyle is not None:
                sid = pStyle.get(f'{{{W}}}val', '')
                if sid in ('Heading1', 'Heading2', 'Heading3'):
                    heading_ea = 'SimHei'

        for r in p.iter(f'{{{W}}}r'):
            if id(r) in math_run_ids or id(r) in hl_run_ids:
                continue

            rPr = ensure_w_rPr(r)

            # Skip runs with hyperlink character style
            rStyle = rPr.find(f'{{{W}}}rStyle')
            if rStyle is not None and rStyle.get(f'{{{W}}}val', '') == HYPERLINK_STYLE:
                continue

            fonts = rPr.find(f'{{{W}}}rFonts')
            if fonts is None:
                fonts = ET.SubElement(rPr, f'{{{W}}}rFonts')
            fonts.set(f'{{{W}}}eastAsia', heading_ea)
            fonts.set(f'{{{W}}}ascii', 'Times New Roman')
            fonts.set(f'{{{W}}}hAnsi', 'Times New Roman')
            fonts.set(f'{{{W}}}cs', 'Times New Roman')

    tree.write(doc_path, xml_declaration=True, encoding='utf-8')
    print("Fixed run-level fonts: hybrid Chinese/Western applied")


# ====== PHASE 6: PREVENT TABLE ROW SPLITTING ======
def prevent_row_split(doc_path):
    """Add cantSplit to all table rows to prevent cross-page breaking."""
    tree = ET.parse(doc_path)
    root = tree.getroot()
    W = NS['w']

    for tr in root.iter(f'{{{W}}}tr'):
        trPr = tr.find(f'{{{W}}}trPr')
        if trPr is None:
            trPr = ET.Element(f'{{{W}}}trPr')
            tr.insert(0, trPr)
        cant = trPr.find(f'{{{W}}}cantSplit')
        if cant is None:
            ET.SubElement(trPr, f'{{{W}}}cantSplit', {f'{{{W}}}val': 'true'})

    tree.write(doc_path, xml_declaration=True, encoding='utf-8')
    print("Added cantSplit to all table rows")


# ====== MAIN ======
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 patch_styles.py <docx_path> [--styles-only]")
        print("  Patches styles in a Pandoc-generated DOCX and adds page numbers.")
        print("  --styles-only: patch the reference docx styles.xml only (for pre-pandoc use)")
        sys.exit(1)

    target = sys.argv[1]
    styles_only = '--styles-only' in sys.argv

    if styles_only:
        # Old mode: patch reference docx styles.xml
        patch_styles_xml(target)
    else:
        # New mode: unpack docx, patch styles, add page numbers, repack
        tmpdir = tempfile.mkdtemp()
        try:
            with zipfile.ZipFile(target, 'r') as zf:
                zf.extractall(tmpdir)

            styles_path = os.path.join(tmpdir, 'word', 'styles.xml')
            if os.path.exists(styles_path):
                patch_styles_xml(styles_path)

            # Patch document.xml: equation numbers + title line break
            doc_path = os.path.join(tmpdir, 'word', 'document.xml')
            if os.path.exists(doc_path):
                patch_document_xml(doc_path)

            # Fix run-level fonts (hybrid Chinese/Western)
            if os.path.exists(doc_path):
                fix_run_level_fonts(doc_path)
            if os.path.exists(doc_path):
                inject_toc_and_page_breaks(doc_path)

            # Format tables: three-line style + column widths
            if os.path.exists(doc_path):
                format_tables(doc_path)

            # Prevent table row splitting across pages
            if os.path.exists(doc_path):
                prevent_row_split(doc_path)

            # Repack
            os.remove(target)
            with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root_dir, dirs, files in os.walk(tmpdir):
                    for fname in files:
                        fpath = os.path.join(root_dir, fname)
                        arcname = os.path.relpath(fpath, tmpdir)
                        zf.write(fpath, arcname)

            # Now add page numbers
            add_page_numbers(target)

        finally:
            shutil.rmtree(tmpdir)
