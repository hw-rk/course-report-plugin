#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

PASS=0
FAIL=0

pass() { echo "  PASS: $1"; PASS=$((PASS + 1)); }
fail() { echo "  FAIL: $1"; FAIL=$((FAIL + 1)); }

# ========================================================================== #
# Phase 1: init-report-project
# ========================================================================== #
echo ""
echo "=== Phase 1: init-report-project ==="
echo ""

INIT_TMP="$(mktemp -d)"
export CLAUDE_PLUGIN_ROOT="$PLUGIN_ROOT"
bash "$PLUGIN_ROOT/scripts/init_report_project.sh" "$INIT_TMP"

# verify skeleton
for f in \
  metadata.yaml \
  report.md \
  chapters/00_abstract.md \
  chapters/01_introduction.md \
  chapters/07_conclusion.md \
  references/references.bib \
  references/literature_matrix.md \
  template/reference.docx \
  template/gb-t-7714-2015-numeric.csl \
; do
  [ -f "$INIT_TMP/$f" ] && pass "$f" || fail "$f missing"
done

for d in \
  figures/original \
  figures/processed \
  outputs \
; do
  [ -d "$INIT_TMP/$d" ] && pass "$d/" || fail "$d/ missing"
done

# idempotency: run again, expect all skipped
echo ""
echo "--- Idempotency check (all skipped) ---"
bash "$PLUGIN_ROOT/scripts/init_report_project.sh" "$INIT_TMP" 2>&1 | grep -c 'SKIP' >/dev/null && pass "idempotency: files skipped" || fail "idempotency: no SKIP output"

rm -rf "$INIT_TMP"

# ========================================================================== #
# Phase 2: build flow (smoke-project)
# ========================================================================== #
echo ""
echo "=== Phase 2: build flow (smoke-project) ==="
echo ""

BUILD_TMP="$(mktemp -d)"
cp -R "$PLUGIN_ROOT/tests/smoke-project/"* "$BUILD_TMP/"
cd "$BUILD_TMP"

bash "$PLUGIN_ROOT/scripts/preflight.sh" && pass "preflight" || fail "preflight"
python3 "$PLUGIN_ROOT/scripts/check_citations.py" --chapters chapters --bib references/references.bib && pass "check_citations" || fail "check_citations"
bash "$PLUGIN_ROOT/scripts/build_docx.sh" && pass "build_docx" || fail "build_docx"
test -f "$BUILD_TMP/outputs/report_final.docx" && pass "output exists" || fail "output missing"

DOCX="$BUILD_TMP/outputs/report_final.docx"

# Phase 3a: verify_styles.py
if python3 "$PLUGIN_ROOT/scripts/verify_styles.py" "$DOCX" 2>&1; then
  pass "verify_styles"
else
  fail "verify_styles"
fi

# Phase 3b: validate_docx.py
if python3 "$PLUGIN_ROOT/scripts/validate_docx.py" "$DOCX" 2>&1; then
  pass "validate_docx"
else
  fail "validate_docx"
fi

# Phase 3c: LibreOffice PDF conversion (mandatory)
if ! command -v soffice >/dev/null 2>&1; then
  fail "soffice not installed -- LibreOffice is required for DOCX validation"
else
  PDF_OUT="$BUILD_TMP/outputs/report_final.pdf"
  if soffice --headless --convert-to pdf --outdir "$BUILD_TMP/outputs" "$DOCX" >/dev/null 2>&1; then
    [ -f "$PDF_OUT" ] && pass "PDF conversion (soffice)" || fail "PDF conversion: no output"
  else
    fail "PDF conversion: error"
  fi
fi

# Phase 3d: Check for duplicate figure captions
if python3 -c "
import zipfile, xml.etree.ElementTree as ET
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
with zipfile.ZipFile('$DOCX', 'r') as zf:
    tree = ET.parse(zf.open('word/document.xml'))
    root = tree.getroot()
    captions = []
    for p in root.iter(f'{{{W}}}p'):
        texts = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        texts = texts.strip()
        if texts.startswith('图') or texts.startswith('Figure'):
            captions.append(texts)
    dupes = len(captions) - len(set(captions))
    if dupes:
        print(f'FAIL: {dupes} duplicate figure caption(s)')
        exit(1)
    else:
        print(f'PASS: {len(captions)} unique figure caption(s)')
" 2>&1; then
  pass "duplicate caption check"
else
  fail "duplicate caption check"
fi

# Phase 3e: Check merged markdown for residual heading patterns
echo "--- Checking merged markdown ---"
MERGE_CHECK="$BUILD_TMP/build_report_check.md"
> "$MERGE_CHECK"
for f in "$BUILD_TMP/chapters/"*.md; do
  if [ -s "$MERGE_CHECK" ]; then printf "\n\n" >> "$MERGE_CHECK"; fi
  cat "$f" >> "$MERGE_CHECK"
done
if grep -qE '。[[:space:]]*#[[:space:]]*[0-9]' "$MERGE_CHECK" 2>/dev/null; then
  fail "residual # patterns in merged chapters"
else
  pass "no residual # patterns in merged chapters"
fi
rm -f "$MERGE_CHECK"

rm -rf "$BUILD_TMP"

# ========================================================================== #
# Summary
# ========================================================================== #
echo ""
echo "============================================"
echo " Smoke test: $PASS passed, $FAIL failed"
echo "============================================"
[ "$FAIL" -eq 0 ] || exit 1
