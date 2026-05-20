Read AGENTS.md carefully and follow it as the operating manual for this repository.

Goal: build the same AI project secretary workflow demonstrated in ChatGPT, but inside this repo.

Start with the local-import MVP only:

1. Parse all LINE exported `.txt` files in `raw/line-exports/`.
2. Normalize them into `data/normalized_messages.jsonl` using the schema in `schemas/line_message.schema.json`.
3. Generate:
   - `reports/initial-project-brief.md`
   - `reports/open-actions-first-pass.md`
   - `wiki/index.md`
   - `wiki/groups/*.md`
   - `wiki/topics/*.md`
   - `wiki/timeline.md`
   - `wiki/log.md`
4. Use Thai for reports.
5. Redact passwords, tokens, and private phone numbers in generated reports.
6. Keep raw sources immutable.
7. Include evidence references like `[group-slug:000042]` for important findings.
8. Do not build a web dashboard yet.
9. Do not implement live LINE webhook yet unless I explicitly ask.

After generating the first pass, show me:

- executive summary
- workstreams found
- top open actions
- top risks/blockers
- cross-group dependencies
- which extraction rules should be improved next

Run tests if available. If tests are missing, add basic tests for LINE parser, topic classifier, redaction, and evidence references.
