#!/usr/bin/env python3
"""Insert images into DOCX at placeholder positions."""
import argparse, yaml, os, sys, shutil, zipfile, tempfile, re, xml.etree.ElementTree as ET

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PIC = 'http://schemas.openxmlformats.org/drawingml/2006/picture'
RELS_NS = 'http://schemas.openxmlformats.org/package/2006/relationships'

def insert_images(docx_path, figures_yaml, output_path):
    if not os.path.exists(figures_yaml):
        print(f"No figures manifest: {figures_yaml}")
        return
    with open(figures_yaml) as f:
        data = yaml.safe_load(f) or {}
    figs = {fig['id']: fig for fig in data.get('figures', [])}
    if not figs:
        print("No figures in manifest")
        return

    # Backup
    bak = docx_path + '.bak'
    shutil.copy2(docx_path, bak)

    tmp = tempfile.mkdtemp()
    try:
        with zipfile.ZipFile(docx_path, 'r') as zf:
            zf.extractall(tmp)

        doc_path = os.path.join(tmp, 'word', 'document.xml')
        media_dir = os.path.join(tmp, 'word', 'media')
        rels_path = os.path.join(tmp, 'word', '_rels', 'document.xml.rels')
        os.makedirs(media_dir, exist_ok=True)

        ET.register_namespace('w', W.split('}')[0].strip('{'))
        ET.register_namespace('wp', WP.split('}')[0].strip('{'))
        ET.register_namespace('a', A.split('}')[0].strip('{'))
        ET.register_namespace('r', R.split('}')[0].strip('{'))
        ET.register_namespace('pic', PIC.split('}')[0].strip('{'))

        doc_text = ''
        with open(doc_path, 'r', encoding='utf-8') as f:
            doc_text = f.read()

        # Process placeholders
        placeholder_pattern = re.compile(r'\{\{figure:([^}]+)\}\}')
        replacements = []
        for m in placeholder_pattern.finditer(doc_text):
            fid = m.group(1)
            if fid in figs:
                replacements.append((m.start(), m.end(), fid))
                print(f"  Found placeholder: {fid}")

        if not replacements:
            print("No figure placeholders found in DOCX — nothing to do")
            return

        # For each replacement, insert image after the placeholder paragraph
        # Parse document to find the paragraph containing the placeholder
        tree = ET.parse(doc_path)
        root = tree.getroot()
        body = root.find(f'{{{W.split("}")[0].strip("{")}}}body')
        
        # Load rels
        rels_tree = ET.parse(rels_path)
        rels_root = rels_tree.getroot()
        rel_ns = R.split('}')[0].strip('{')
        
        # Find max rId
        existing_rids = [int(r.get('Id', 'rId0').replace('rId','')) for r in rels_root]
        next_rid = max(existing_rids) + 1 if existing_rids else 50

        for start, end, fid in replacements:
            fig = figs[fid]
            img_path = fig.get('processed', fig.get('source', ''))
            if not os.path.exists(img_path):
                print(f"  SKIP {fid}: image not found: {img_path} (run manage_figures.py first)")
                continue
            
            # Copy image to media
            ext = os.path.splitext(img_path)[1].lower()
            media_name = f'image_fig_{fid}{ext}'
            shutil.copy2(img_path, os.path.join(media_dir, media_name))

            # Add relationship (with correct namespace)
            rid = f'rId{next_rid}'
            rel = ET.SubElement(rels_root, f'{{{RELS_NS}}}Relationship')
            rel.set('Id', rid)
            rel.set('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
            rel.set('Target', f'media/{media_name}')
            next_rid += 1

            # Add content type if needed
            ct_path = os.path.join(tmp, '[Content_Types].xml')
            ct_tree = ET.parse(ct_path)
            ct_root = ct_tree.getroot()
            ct_ns = 'http://schemas.openxmlformats.org/package/2006/content-types'
            ext_map = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif'}
            mime = ext_map.get(ext, 'image/png')
            has_ct = False
            for el in ct_root:
                if el.get('Extension') == ext.lstrip('.'):
                    has_ct = True
                    break
            if not has_ct:
                ET.SubElement(ct_root, f'{{{ct_ns}}}Default', {'Extension': ext.lstrip('.'), 'ContentType': mime})
            ET.indent(ct_tree, space='  ')
            ct_tree.write(ct_path, xml_declaration=True, encoding='utf-8')

            # Find the paragraph containing the placeholder and replace with image + caption
            for p in body.iter(f'{{{W.split("}")[0].strip("{")}}}p'):
                texts = ''.join([t.text or '' for t in p.iter(f'{{{W.split("}")[0].strip("{")}}}t')])
                if f'{{{{figure:{fid}}}}}' in texts:
                    # Get image dimensions
                    from PIL import Image
                    img = Image.open(img_path)
                    w_cm = fig.get('width_cm', 12)
                    # Convert cm to EMU (1 cm = 360000 EMU)
                    w_emu = int(w_cm * 360000)
                    h_emu = int(w_emu * img.height / img.width)

                    # Create image paragraph (centered)
                    img_p = ET.Element(f'{{{W.split("}")[0].strip("{")}}}p')
                    img_pPr = ET.SubElement(img_p, f'{{{W.split("}")[0].strip("{")}}}pPr')
                    ET.SubElement(img_pPr, f'{{{W.split("}")[0].strip("{")}}}jc', {f'{{{W.split("}")[0].strip("{")}}}val': 'center'})
                    img_r = ET.SubElement(img_p, f'{{{W.split("}")[0].strip("{")}}}r')
                    drawing = ET.SubElement(img_r, f'{{{W.split("}")[0].strip("{")}}}drawing')
                    inline = ET.SubElement(drawing, f'{{{WP.split("}")[0].strip("{")}}}inline')
                    ET.SubElement(inline, f'{{{WP.split("}")[0].strip("{")}}}extent', {'cx': str(w_emu), 'cy': str(h_emu)})
                    ET.SubElement(inline, f'{{{WP.split("}")[0].strip("{")}}}docPr', {'id': str(100 + int(fid.split('-')[-1]) if '-' in fid else 100), 'name': f'Figure {fid}'})
                    graphic = ET.SubElement(inline, f'{{{A.split("}")[0].strip("{")}}}graphic')
                    gData = ET.SubElement(graphic, f'{{{A.split("}")[0].strip("{")}}}graphicData', {'uri': 'http://schemas.openxmlformats.org/drawingml/2006/picture'})
                    pic = ET.SubElement(gData, f'{{{PIC.split("}")[0].strip("{")}}}pic')
                    nvPicPr = ET.SubElement(pic, f'{{{PIC.split("}")[0].strip("{")}}}nvPicPr')
                    cNvPr = ET.SubElement(nvPicPr, f'{{{PIC.split("}")[0].strip("{")}}}cNvPr', {'id': '0', 'name': f'fig-{fid}'})
                    cNvPicPr = ET.SubElement(nvPicPr, f'{{{PIC.split("}")[0].strip("{")}}}cNvPicPr')
                    blipFill = ET.SubElement(pic, f'{{{PIC.split("}")[0].strip("{")}}}blipFill')
                    blip = ET.SubElement(blipFill, f'{{{A.split("}")[0].strip("{")}}}blip', {f'{{{R.split("}")[0].strip("{")}}}embed': rid})
                    stretch = ET.SubElement(blipFill, f'{{{A.split("}")[0].strip("{")}}}stretch')
                    ET.SubElement(stretch, f'{{{A.split("}")[0].strip("{")}}}fillRect')
                    spPr = ET.SubElement(pic, f'{{{PIC.split("}")[0].strip("{")}}}spPr')
                    xfrm = ET.SubElement(spPr, f'{{{A.split("}")[0].strip("{")}}}xfrm')
                    ET.SubElement(xfrm, f'{{{A.split("}")[0].strip("{")}}}off', {'x': '0', 'y': '0'})
                    ET.SubElement(xfrm, f'{{{A.split("}")[0].strip("{")}}}ext', {'cx': str(w_emu), 'cy': str(h_emu)})
                    prstGeom = ET.SubElement(spPr, f'{{{A.split("}")[0].strip("{")}}}prstGeom', {'prst': 'rect'})
                    ET.SubElement(prstGeom, f'{{{A.split("}")[0].strip("{")}}}avLst')

                    W_URI = W.split('}')[0].strip('{')

                    # Check for existing user-written caption in the NEXT paragraph
                    # Match caption patterns: "图 1", "图1", "Figure 1", "FIG 1", etc.
                    caption_re = re.compile(r'^(图\s*\d|Figure\s*\d|FIG\s*\d|图\s)')
                    parent = body
                    p_idx = list(parent).index(p)
                    user_caption_para = None
                    if p_idx + 1 < len(list(parent)):
                        next_p = list(parent)[p_idx + 1]
                        next_texts = ''.join([t.text or '' for t in next_p.iter(f'{{{W_URI}}}t')])
                        next_texts = next_texts.strip()
                        if caption_re.match(next_texts):
                            user_caption_para = next_p
                            print(f"  Found existing caption for {fid}: '{next_texts[:50]}...'")

                    # Clear the placeholder paragraph
                    for r in list(p.findall(f'{{{W_URI}}}r')):
                        p.remove(r)

                    if user_caption_para is not None:
                        # User already wrote a caption — insert only the image, keep the caption
                        parent.insert(p_idx + 1, img_p)
                        print(f"  Inserted: {fid} ({w_cm}cm wide) (kept existing user caption)")
                    else:
                        # Create auto-caption paragraph from figures.yaml
                        cap_p = ET.Element(f'{{{W_URI}}}p')
                        cap_pPr = ET.SubElement(cap_p, f'{{{W_URI}}}pPr')
                        ET.SubElement(cap_pPr, f'{{{W_URI}}}jc', {f'{{{W_URI}}}val': 'center'})
                        cap_r = ET.SubElement(cap_p, f'{{{W_URI}}}r')
                        cap_rPr = ET.SubElement(cap_r, f'{{{W_URI}}}rPr')
                        ET.SubElement(cap_rPr, f'{{{W_URI}}}sz', {f'{{{W_URI}}}val': '18'})
                        ET.SubElement(cap_rPr, f'{{{W_URI}}}szCs', {f'{{{W_URI}}}val': '18'})
                        cap_t = ET.SubElement(cap_r, f'{{{W_URI}}}t')
                        cap_t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
                        cap_t.text = fig.get('caption', f'Figure {fid}')
                        parent.insert(p_idx + 1, cap_p)
                        parent.insert(p_idx + 1, img_p)
                        print(f"  Inserted: {fid} ({w_cm}cm wide) with auto-caption")

        # Save rels
        ET.indent(rels_tree, space='  ')
        rels_tree.write(rels_path, xml_declaration=True, encoding='utf-8')
        # Save document
        ET.indent(tree, space='  ')
        tree.write(doc_path, xml_declaration=True, encoding='utf-8')

        # Repack
        os.remove(output_path) if os.path.exists(output_path) else None
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root_dir, dirs, files in os.walk(tmp):
                for fname in files:
                    fpath = os.path.join(root_dir, fname)
                    arcname = os.path.relpath(fpath, tmp)
                    zf.write(fpath, arcname)
        print(f"Output: {output_path}")

    finally:
        shutil.rmtree(tmp)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--docx', required=True)
    p.add_argument('--figures', default='figures/figures.yaml')
    p.add_argument('--output', default=None)
    args = p.parse_args()
    output = args.output or args.docx
    insert_images(args.docx, args.figures, output)
