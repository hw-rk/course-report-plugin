#!/usr/bin/env python3
"""Manage figure assets: validate, resize, crop, compress, generate manifest."""
import argparse, yaml, os, sys
from pathlib import Path
try:
    from PIL import Image
except ImportError:
    print("Error: pillow not installed. Run: pip install pillow")
    sys.exit(1)

def process_figure(fig, input_dir, output_dir):
    src = Path(input_dir) / fig.get('source', '')
    if not src.exists():
        print(f"  WARNING: source not found: {src}")
        return False
    processed_path = fig.get('processed', f"figures/processed/{fig['id']}.png")
    dst = Path(processed_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src)
    # Crop
    crop = fig.get('crop', {})
    if crop:
        l, t, r, b = crop.get('left',0), crop.get('top',0), crop.get('right',0), crop.get('bottom',0)
        img = img.crop((l, t, img.width - r, img.height - b))
    # Resize
    resize = fig.get('resize', {})
    if resize:
        mw = resize.get('max_width_px')
        mh = resize.get('max_height_px')
        if mw or mh:
            ratio = img.width / img.height
            w = mw or int(mh * ratio)
            h = mh or int(mw / ratio)
            img = img.resize((w, h), Image.LANCZOS)
    img.save(dst)
    print(f"  Processed: {src} -> {dst} ({img.width}x{img.height})")
    return True

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--manifest', default='figures/figures.yaml')
    p.add_argument('--input-dir', default='figures/original')
    p.add_argument('--output-dir', default='figures/processed')
    args = p.parse_args()
    if not os.path.exists(args.manifest):
        print(f"No manifest found: {args.manifest}")
        return
    with open(args.manifest) as f:
        data = yaml.safe_load(f) or {}
    figs = data.get('figures', [])
    if not figs:
        print("No figures in manifest")
        return
    ok = 0
    for fig in figs:
        if process_figure(fig, args.input_dir, args.output_dir):
            ok += 1
    print(f"Processed {ok}/{len(figs)} figures")

if __name__ == '__main__':
    main()
