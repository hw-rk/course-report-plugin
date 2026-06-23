#!/usr/bin/env bash
set -euo pipefail

# --------------------------------------------------------------------------- #
# init_report_project.sh
# Scaffold a new course-report project from plugin templates.
# Usage: bash init_report_project.sh
# --------------------------------------------------------------------------- #

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"
TEMPLATES="$PLUGIN_ROOT/templates"
DEST="${1:-$PWD}"

echo "============================================"
echo " course-report-plugin: init-report-project"
echo "============================================"
echo ""
echo "Source: $TEMPLATES"
echo "Target: $DEST"
echo ""

# -- helpers --------------------------------------------------------------- #
skipped=0
created=0

copy_if_missing() {
  local src="$1"
  local dst="$2"
  if [ -e "$dst" ]; then
    echo "  [SKIP] $dst (already exists)"
    skipped=$((skipped + 1))
  else
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
    echo "  [OK]   $dst"
    created=$((created + 1))
  fi
}

mkdir_if_missing() {
  local dir="$1"
  if [ -d "$dir" ]; then
    echo "  [SKIP] $dir/ (already exists)"
    skipped=$((skipped + 1))
  else
    mkdir -p "$dir"
    echo "  [OK]   $dir/"
    created=$((created + 1))
  fi
}

# -- project skeleton ------------------------------------------------------ #

echo "--- Copying project skeleton ---"
echo ""

# metadata.yaml
copy_if_missing "$TEMPLATES/metadata.yaml" "$DEST/metadata.yaml"

# report.md
copy_if_missing "$TEMPLATES/report.md" "$DEST/report.md"

# chapters/
for md in "$TEMPLATES"/chapters/*.md; do
  name="$(basename "$md")"
  copy_if_missing "$md" "$DEST/chapters/$name"
done

# references/
copy_if_missing "$TEMPLATES/references/references.bib" "$DEST/references/references.bib"
copy_if_missing "$TEMPLATES/references/literature_matrix.md" "$DEST/references/literature_matrix.md"

# template/
copy_if_missing "$TEMPLATES/reference.docx" "$DEST/template/reference.docx"
copy_if_missing "$TEMPLATES/gb-t-7714-2015-numeric.csl" "$DEST/template/gb-t-7714-2015-numeric.csl"

# -- directories ----------------------------------------------------------- #

echo ""
echo "--- Creating directories ---"
echo ""

mkdir_if_missing "$DEST/figures/original"
mkdir_if_missing "$DEST/figures/processed"
mkdir_if_missing "$DEST/outputs"

# -- summary --------------------------------------------------------------- #

echo ""
echo "============================================"
echo " Done: $created created, $skipped skipped"
echo "============================================"
echo ""
echo "Next steps:"
echo "  1. Edit metadata.yaml with your report details"
echo "  2. /course-report-plugin:build-outline"
echo "  3. /course-report-plugin:search-literature"
echo "  4. /course-report-plugin:draft-chapter"
echo "  5. /course-report-plugin:audit-citations"
echo "  6. /course-report-plugin:export-docx"
