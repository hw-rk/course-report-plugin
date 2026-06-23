#!/usr/bin/env bash
set -euo pipefail
echo "[course-report-plugin] Preflight check"
missing=0
check_cmd() {
  if command -v "$1" >/dev/null 2>&1; then echo "OK: $1"
  else echo "MISSING: $1"; missing=1; fi
}
check_cmd python3
check_cmd pandoc
check_cmd soffice
python3 -c 'import yaml, docx, lxml, PIL, bibtexparser; print("OK: Python modules")' 2>/dev/null || { echo "MISSING Python modules. Install: pip install -r requirements.txt"; missing=1; }
[ "$missing" -ne 0 ] && { echo "Preflight failed."; exit 1; }
echo "Preflight passed."
