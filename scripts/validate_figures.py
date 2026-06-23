#!/usr/bin/env python3
"""Validate figure manifest and assets."""
import argparse, yaml, os, sys

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--manifest', default='figures/figures.yaml')
    args = p.parse_args()
    if not os.path.exists(args.manifest):
        print(f"Manifest not found: {args.manifest}")
        sys.exit(1)
    with open(args.manifest) as f:
        data = yaml.safe_load(f) or {}
    figs = data.get('figures', [])
    errors = 0
    ids = set()
    for fig in figs:
        fid = fig.get('id')
        if not fid:
            print(f"ERROR: figure missing id"); errors += 1; continue
        if fid in ids:
            print(f"ERROR: duplicate id: {fid}"); errors += 1
        ids.add(fid)
        src = fig.get('source', '')
        if not os.path.exists(src):
            print(f"WARNING: source not found: {src}"); errors += 1
        if not fig.get('caption'):
            print(f"WARNING: no caption for {fid}")
        processed = fig.get('processed', '')
        if processed and not os.path.exists(processed):
            print(f"WARNING: processed not found: {processed}")
    print(f"Validated {len(figs)} figures, {errors} errors/warnings")
    sys.exit(0 if errors == 0 else 1)

if __name__ == '__main__':
    main()
