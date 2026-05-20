# Logic-Only Handoff

This package is for handing the project-secretary logic to another team without raw LINE chat data.

## What To Send

Send these files and folders:

```text
SKILL.md
AGENTS.md
README.md
CODEX_CHECKLIST.md
.env.example
.gitignore
requirements.txt
docs/
prompts/
scripts/
schemas/
tests/
integrations/
wiki/bases/
```

Keep these folders as empty placeholders only:

```text
raw/line-exports/
raw/line-logs/
raw/meeting-notes/
raw/documents/
data/
reports/
wiki/action-items/
wiki/decisions/
wiki/groups/
wiki/risks/
wiki/topics/
```

## What Not To Send

Do not send:

```text
.env
raw LINE chat exports
Google Sheet shortcuts that point to real chat logs
data/normalized_messages.jsonl
data/parsed_summary.json
reports/*.md generated from real chat
wiki pages generated from real chat
__pycache__/
*.pyc
.DS_Store
```

## First Steps For The Receiving Team

1. Read `SKILL.md`, `AGENTS.md`, and `README.md`.
2. Install dependencies with `python3 -m pip install -r requirements.txt`.
3. Run tests with `python3 -m unittest discover tests`.
4. Put approved project source files into `raw/` only after consent/privacy review.
5. Run parser and report generator:

```bash
python3 scripts/parse_line_exports.py --input raw/line-exports --output data
python3 scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .
```

## Privacy Note

The logic can be shared widely inside the team. Raw chat logs and generated outputs should only be shared with authorized people because they can contain personal data, project-sensitive facts, or private credentials before redaction.
