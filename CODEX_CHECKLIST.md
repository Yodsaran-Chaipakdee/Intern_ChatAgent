# Codex Checklist

## First run

- [x] Read `AGENTS.md`
- [x] Run tests: `python -m unittest discover tests`
- [x] Put real LINE export `.txt` files in `raw/line-exports/`
- [x] Run parser: `python scripts/parse_line_exports.py --input raw/line-exports --output data`
- [x] Run report generator: `python scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .`
- [x] Review `reports/initial-project-brief.md`
- [x] Review `reports/open-actions-first-pass.md`
- [x] Improve extraction rules based on missed/false-positive actions

## Before live LINE bot

- [ ] Add consent notice to the LINE group
- [ ] Define authorized report viewers
- [ ] Define retention/deletion/export policy
- [ ] Confirm raw log storage is private
- [ ] Confirm reports redact passwords/tokens/phone numbers
- [ ] Test webhook in a fake group first
