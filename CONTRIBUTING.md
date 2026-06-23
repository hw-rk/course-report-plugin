# Contributing

Contributions are welcome.

## Development Setup

```bash
git clone https://github.com/<your-username>/course-report-plugin.git
cd course-report-plugin
pip install -r requirements.txt
```

## Validation

Before submitting changes, run:

```bash
claude plugin validate .
claude plugin validate . --strict
bash scripts/smoke_test.sh
```

## Coding Guidelines

- Do not hard-code local absolute paths.
- Do not commit generated DOCX/PDF outputs.
- Keep plugin skills self-contained.
- Keep scripts executable and documented.
- Preserve compatibility with Claude Code local plugin loading.
- Add tests for any DOCX post-processing change.

## Reporting Issues

Please include:

- Operating system
- Claude Code version
- Pandoc version
- Python version
- Minimal reproduction project
- Error logs
