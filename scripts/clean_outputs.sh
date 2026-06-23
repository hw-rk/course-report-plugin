#!/usr/bin/env bash
set -euo pipefail
rm -f build_report.md report.docx report_final.docx report.pdf *.log *.aux *.toc *.out *.synctex.gz
[ -d outputs ] && rm -f outputs/*.docx outputs/*.pdf outputs/*.log
echo "Cleaned generated outputs."
