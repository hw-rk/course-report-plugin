#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(pwd)"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"

CHAPTERS_DIR="$PROJECT_ROOT/chapters"
REFERENCES_BIB="$PROJECT_ROOT/references/references.bib"
METADATA="$PROJECT_ROOT/metadata.yaml"
OUTPUTS_DIR="$PROJECT_ROOT/outputs"

LOCAL_REF="$PROJECT_ROOT/template/reference.docx"
LOCAL_CSL="$PROJECT_ROOT/template/gb-t-7714-2015-numeric.csl"
PLUGIN_REF="$PLUGIN_ROOT/templates/reference.docx"
PLUGIN_CSL="$PLUGIN_ROOT/templates/gb-t-7714-2015-numeric.csl"

REFERENCE_DOCX="${LOCAL_REF}"
CSL="${LOCAL_CSL}"
[ ! -f "$REFERENCE_DOCX" ] && REFERENCE_DOCX="$PLUGIN_REF"
[ ! -f "$CSL" ] && CSL="$PLUGIN_CSL"

mkdir -p "$OUTPUTS_DIR"

[ ! -d "$CHAPTERS_DIR" ] && { echo "Missing chapters/"; exit 1; }
[ ! -f "$METADATA" ] && { echo "Missing metadata.yaml"; exit 1; }
[ ! -f "$REFERENCES_BIB" ] && { echo "Missing references.bib"; exit 1; }

BUILD_MD="$PROJECT_ROOT/build_report.md"
FINAL_DOCX="$OUTPUTS_DIR/report_final.docx"

# Merge chapters with blank-line separation (sorted)
> "$BUILD_MD"
for f in "$CHAPTERS_DIR"/*.md; do
  if [ -s "$BUILD_MD" ]; then
    printf "\n\n" >> "$BUILD_MD"
  fi
  cat "$f" >> "$BUILD_MD"
done

pandoc "$BUILD_MD" \
  --from markdown+tex_math_dollars+raw_attribute \
  --to docx \
  --metadata-file "$METADATA" \
  --citeproc \
  --bibliography "$REFERENCES_BIB" \
  --csl "$CSL" \
  --reference-doc "$REFERENCE_DOCX" \
  --output "$FINAL_DOCX"

python3 "$PLUGIN_ROOT/scripts/patch_styles.py" "$FINAL_DOCX"

if [ -f "$PROJECT_ROOT/figures/figures.yaml" ]; then
  FIG_YAML="$PROJECT_ROOT/figures/figures.yaml"
  if python3 -c "import yaml; d=yaml.safe_load(open('$FIG_YAML')); assert d and d.get('figures')" 2>/dev/null; then
    python3 "$PLUGIN_ROOT/scripts/patch_docx_images.py" \
      --docx "$FINAL_DOCX" \
      --figures "$FIG_YAML" \
      --output "$FINAL_DOCX" || echo "WARNING: figure patching had issues — check images"
  fi
fi

# Canonicalize: re-serialize through python-docx to fix XML inconsistencies
python3 "$PLUGIN_ROOT/scripts/canonicalize_docx.py" "$FINAL_DOCX"

# Auto-validate: style check and structural integrity
echo "--- Verifying styles ---"
python3 "$PLUGIN_ROOT/scripts/verify_styles.py" "$FINAL_DOCX"
echo "--- Validating DOCX ---"
python3 "$PLUGIN_ROOT/scripts/validate_docx.py" "$FINAL_DOCX"

rm -f "$BUILD_MD"
echo "Built: $FINAL_DOCX"
