# System Analysis: AI Project Secretary for Thai LINE Workflows

## 1. High-Level Architecture Overview

This repository is a starter implementation for an AI project secretary / project manager assistant. The intended product is not just a chat summarizer. It is a project memory system that ingests LINE coordination data, extracts operational knowledge, and maintains a persistent project wiki plus management reports.

The current architecture is a local, file-based pipeline:

```text
raw source files
  -> parser / normalizer
  -> normalized JSONL messages
  -> rule-based extraction and classification
  -> markdown wiki pages
  -> markdown reports
```

The important architectural decision is that the system compiles project knowledge into durable markdown artifacts instead of relying only on retrieval at question time. This follows LLM Wiki principles: source material is converted into structured, linked, evidence-backed pages that accumulate over time.

Current layers:

1. Source layer: raw LINE exports, CSV logs, Google Sheet pointers, meeting notes, and documents.
2. Normalization layer: deterministic Python parser converts messages into `data/normalized_messages.jsonl`.
3. Classification layer: keyword rules tag messages into workstreams and detect candidate actions, risks, and decisions.
4. Memory layer: markdown pages under `wiki/` act as persistent project memory.
5. Reporting layer: generated reports under `reports/` summarize project status for PMs and executives.
6. Governance layer: `AGENTS.md`, privacy docs, consent notice, and redaction rules define safe operation.

Future target architecture:

```text
LINE exports / Google Sheets / live webhook / meeting notes / documents
  -> ingestion queue
  -> normalized message store
  -> evidence index
  -> LLM extraction pipeline
  -> entity / task / decision / risk memory
  -> wiki update engine
  -> daily, weekly, monthly, and cross-group reports
  -> PM review and correction loop
```

The current system should remain simple and auditable until the extraction quality is good enough to justify live automation.

## 2. Purpose of Each Folder and File

### Root Files

`README.md`

Entry-point instructions for using the starter kit. It explains the intended raw-to-data-to-reports workflow and points the user to the first Codex prompt.

`AGENTS.md`

The main operating manual for AI agents working in this repository. It defines mission, principles, MVP scope, evidence rules, default topics, wiki maintenance workflow, report templates, and implementation order.

`SKILL.md`

A compact skill/workflow description for turning approved LINE exports and coordination logs into a markdown wiki and management reports. It overlaps with `AGENTS.md` but is shorter and more operational.

`CODEX_CHECKLIST.md`

A checklist for first-time setup and safe operation before enabling a live LINE bot.

`HANDOFF_LOGIC_ONLY.md`

Instructions for sharing the repository logic without exposing raw LINE data or generated sensitive outputs. This is important because the repository may contain real chat exports during active use.

`.env.example`

Template for future environment configuration. The current MVP does not require secrets.

`.gitignore`

Excludes local environment files, Python cache files, generated data, generated reports, and real raw project data from version control.

`requirements.txt`

Currently states that no external dependencies are required for the MVP. It mentions optional future dependencies such as `jsonschema` and `pytest`.

### `raw/`

Stores original source materials. These files should be treated as immutable audit records.

`raw/line-exports/`

Primary input folder for exported LINE `.txt` chat files. The repository currently contains several LINE export files here.

`raw/line-logs/`

Intended for CSV or Google Sheet based message logs.

`raw/meeting-notes/`

Intended for meeting minutes, field notes, or manually written project notes.

`raw/documents/`

Intended for supporting project documents such as PDFs, contracts, requirements, or acceptance documents.

### `data/`

Stores generated machine-readable data.

Expected files:

`data/normalized_messages.jsonl`

One normalized message per line. This is the main intermediate data product.

`data/parsed_summary.json`

Summary metadata from parsing, including source counts, message counts, date range, output path, and skipped sources.

`data/daily_ingest_state.json`

Created by `scripts/run_daily_ingest.py` to remember the last successful daily ingest.

### `scripts/`

Contains the executable MVP pipeline.

`scripts/common.py`

Shared utility module. It contains:

- topic keyword definitions
- action, risk, and decision keyword definitions
- slug generation
- message type detection
- sensitive data detection
- redaction helpers
- short snippet generation

`scripts/parse_line_exports.py`

Main ingestion and normalization script. It supports:

- LINE `.txt` export parsing
- CSV parsing
- `.gsheet` pointer parsing by downloading Google Sheet CSV
- Bangkok timezone normalization
- source slug generation
- message IDs
- raw line evidence references
- topic tagging
- sensitive flag detection

Outputs:

- `data/normalized_messages.jsonl`
- `data/parsed_summary.json`

`scripts/generate_first_pass.py`

Main report and wiki generator. It reads normalized messages and creates:

- `reports/initial-project-brief.md`
- `reports/open-actions-first-pass.md`
- `wiki/index.md`
- `wiki/control-room.md`
- `wiki/timeline.md`
- `wiki/log.md`
- `wiki/groups/*.md`
- `wiki/topics/*.md`
- `wiki/action-items/*.md`
- `wiki/risks/*.md`
- `wiki/decisions/*.md`
- `wiki/bases/*.base`

The extraction is currently heuristic and keyword-based.

`scripts/run_daily_ingest.py`

Wrapper script that runs parsing and first-pass generation once per Bangkok day unless forced. It is a bridge toward scheduled operation, but it still runs the same local batch workflow.

`scripts/redact_sensitive.py`

Small utility that redacts sensitive values from a text file and prints the result to stdout.

### `schemas/`

Defines intended structured data contracts.

`schemas/line_message.schema.json`

Schema for normalized LINE messages.

`schemas/action_item.schema.json`

Schema for structured action item records.

`schemas/risk.schema.json`

Schema for structured risk records.

`schemas/decision.schema.json`

Schema for structured decision records.

`schemas/report.schema.json`

Schema for generated report metadata.

Important note: the current scripts do not yet validate generated data against these schemas. They are design contracts and should be wired into tests or runtime validation.

### `wiki/`

Persistent markdown project memory. This is the core LLM Wiki layer.

`wiki/index.md`

Generated index linking reports, work queues, topic pages, and group pages.

`wiki/control-room.md`

Generated project control page linking Obsidian Bases, reports, and wiki navigation.

`wiki/timeline.md`

Generated timeline of high-signal tagged messages grouped by date.

`wiki/log.md`

Generated ingest log recording when the wiki was updated.

`wiki/groups/`

Generated group-specific pages. Each page summarizes one LINE source/group, main topics, and evidence samples.

`wiki/topics/`

Generated workstream pages. Examples include CCTV, IoT, BIM, dashboard/API, VR, stakeholder coordination, and contract/admin.

`wiki/action-items/`

Generated candidate action item pages with frontmatter for status, priority, owner, workstream, evidence, and tags.

`wiki/risks/`

Generated candidate risk pages with frontmatter for status, severity, owner, workstream, evidence, and tags.

`wiki/decisions/`

Generated candidate decision pages with frontmatter for status, owner, workstream, evidence, and tags.

`wiki/bases/`

Obsidian Bases definitions for viewing open actions, risks, and decisions as tables.

Current files:

- `open-actions.base`
- `risks.base`
- `decisions.base`

### `reports/`

Human-readable generated reports for project managers and executives.

Expected files:

- `reports/initial-project-brief.md`
- `reports/open-actions-first-pass.md`

The roadmap expects daily, weekly, monthly, and cross-group reports later.

### `prompts/`

Stores prompts that guide Codex or another LLM agent.

`prompts/codex-start-prompt.md`

Initial prompt for running the local MVP. It instructs the agent to read `AGENTS.md`, parse LINE exports, generate reports/wiki pages, keep Thai as the default report language, redact sensitive data, preserve raw sources, include evidence references, and avoid dashboard/live bot work during MVP.

### `docs/`

Human documentation.

`docs/project-secretary-concept.md`

Explains the conceptual difference between a project secretary and a chat summarizer. Defines raw sources, normalized data, wiki, and reports.

`docs/privacy-and-consent.md`

Defines consent and governance requirements before live bot use.

`docs/google-sheet-import.md`

Explains how `.gsheet` pointers and Google Sheet CSV import should work.

`docs/system_analysis.md`

This document.

### `integrations/`

Templates for future external integration.

`integrations/google-apps-script-line-webhook.gs`

Minimal Google Apps Script webhook that receives LINE Messaging API events and appends them to a Google Sheet.

`integrations/line-consent-notice.md`

Consent notice template for live LINE groups.

### `tests/`

Unit tests for current MVP behavior.

`tests/test_parse_line_exports.py`

Tests LINE export parsing, CSV parsing, headerless Google Sheet style parsing, topic detection, and Google Sheet CSV URL construction.

`tests/test_generate_first_pass.py`

Tests evidence references, redaction in generated reports, action item page frontmatter, and Obsidian Base generation.

`tests/test_common.py`

Tests slugification, topic classification, and redaction.

`tests/test_run_daily_ingest.py`

Tests daily ingest state read/write behavior.

`tests/fixtures/synthetic-line-export.txt`

Synthetic LINE export used by parser tests.

## 3. Intended System Workflow

### Current Local MVP Workflow

1. Place approved LINE `.txt` exports in `raw/line-exports/`.
2. Run:

```bash
python scripts/parse_line_exports.py --input raw/line-exports --output data
```

3. The parser reads each `.txt`, `.csv`, or `.gsheet` source and creates normalized messages.
4. Normalized messages are written to `data/normalized_messages.jsonl`.
5. Parse summary metadata is written to `data/parsed_summary.json`.
6. Run:

```bash
python scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .
```

7. The generator creates first-pass management reports in `reports/`.
8. The generator creates or refreshes project memory pages in `wiki/`.
9. PM or project secretary reviews generated action items, risks, and decisions.
10. Extraction rules are improved based on false positives and missed items.

### Future LLM Wiki Workflow

1. Ingest source messages and documents.
2. Normalize all messages into a common schema.
3. Build an evidence index that maps every claim back to source message IDs and raw lines.
4. Use LLM extraction to identify:

- tasks
- owners
- deadlines
- requirements
- issues
- decisions
- blockers
- dependencies
- contradictions
- forgotten tasks

5. Update stable wiki pages instead of overwriting project history.
6. Attach evidence references to every important claim.
7. Generate reports by reading the structured memory and recent messages.
8. Let PMs correct outputs.
9. Feed corrections back into extraction rules, prompts, and schema design.
10. Later, add near real-time ingestion only after governance and quality are reliable.

## 4. Current Implementation Status

### Implemented

- Local LINE `.txt` parsing.
- CSV parsing.
- Google Sheet pointer parsing for readable CSV exports.
- Bangkok timezone handling.
- Normalized message JSONL output.
- Message IDs using `source-slug:000001` style.
- Raw file path and line-number references.
- Rule-based topic classification.
- Rule-based candidate action, risk, and decision detection.
- Sensitive data flagging.
- Redaction for passwords, tokens, and Thai-style phone numbers in generated snippets.
- Initial project brief generation.
- Open actions / risks / decisions first-pass report generation.
- Wiki group pages.
- Wiki topic pages.
- Wiki action item pages with frontmatter.
- Wiki risk pages with frontmatter.
- Wiki decision pages with frontmatter.
- Wiki index, timeline, log, and control room.
- Obsidian Bases files.
- Daily ingest wrapper.
- Basic unit tests.
- Privacy, consent, and handoff documentation.
- Minimal future LINE webhook template.

### Partially Implemented

- Thai language support exists through keyword lists and report text, but it is not yet robust NLP.
- Cross-group correlation exists indirectly through topic and group pages, but there is no explicit dependency or contradiction engine.
- Persistent memory exists as generated markdown, but the generator currently deletes and recreates some generated pages.
- Evidence references exist, but `data/parsed_summary.json` does not yet map every evidence ID to full searchable metadata.
- Schemas exist, but runtime/schema validation is not yet wired in.
- Near-daily automation exists through `run_daily_ingest.py`, but no scheduler is configured.
- Google Sheet import exists, but it depends on sheet sharing/publishing settings.

### Not Yet Implemented

- LLM-based extraction.
- Durable task database or state reconciliation.
- Owner and deadline extraction.
- Task lifecycle tracking across days.
- Forgotten-task detection.
- Real cross-group dependency analysis.
- Contradiction detection.
- Requirements extraction.
- Issue/blocker severity scoring beyond simple keywords.
- Entity resolution for people, organizations, locations, sites, and workstreams.
- Human review workflow.
- Approval workflow for publishing reports.
- Live LINE bot integration in production.
- LINE webhook signature verification.
- Secure storage for live logs.
- Role-based access control.
- Dashboard or API.
- Full Thai NLP segmentation, normalization, or spelling variation handling.
- Vector search / retrieval over historical messages.
- Report distribution by email, LINE, or another channel.

## 5. Missing Components

The biggest missing piece is the intelligence layer that turns chat messages into reliable project-management state.

Recommended missing components:

1. Schema validation

Validate normalized messages and generated structured records against `schemas/*.json`.

2. Evidence index

Create `data/evidence_index.json` or similar. It should map each evidence ID to source file, raw line start/end, timestamp, sender, source group, tags, and sanitized snippet.

3. Structured extraction records

In addition to markdown pages, create machine-readable outputs:

- `data/action_items.jsonl`
- `data/risks.jsonl`
- `data/decisions.jsonl`
- `data/requirements.jsonl`
- `data/issues.jsonl`

4. LLM extraction pipeline

Use the LLM to extract structured candidates from message batches, with strict JSON outputs and evidence IDs.

5. Thai-aware processing

Add Thai-specific handling for:

- informal task language
- polite requests
- implied owners
- Buddhist Era dates
- relative dates such as "พรุ่งนี้", "วันนี้", "วันศุกร์"
- spelling variants and transliterated technical terms

6. State reconciliation

Detect when an old task is completed, superseded, blocked, duplicated, or still open.

7. Cross-group correlation engine

Connect facts across LINE groups by workstream, site, organization, person, asset, issue, and date.

8. Missing-task detector

Identify tasks mentioned in earlier messages but never confirmed complete.

9. Human-in-the-loop review

Add a review file or workflow where PMs can mark extracted items as correct, wrong, merged, closed, or escalated.

10. Report scheduling

Add daily/weekly/monthly generation commands and optionally a scheduler.

11. Secure live ingestion

Before live bot operation:

- consent notice
- LINE signature verification
- secure log store
- retention policy
- deletion/export process
- access control
- bot disable procedure

## 6. Recommended MVP Implementation Order

The MVP should preserve the current file-based architecture and improve reliability before adding real-time features.

### Phase 1: Stabilize Parsing and Evidence

1. Run the existing parser on approved LINE exports.
2. Add schema validation for `normalized_messages.jsonl`.
3. Build a complete evidence index.
4. Add tests for multiline messages, Thai dates, stickers/files/photos, and malformed exports.
5. Make parse failures visible and easy to inspect.

### Phase 2: Improve Rule-Based Extraction

1. Expand Thai keywords for tasks, blockers, deadlines, approvals, and completion.
2. Add deadline detection.
3. Add simple owner detection from sender and nearby mentions.
4. Add status detection: open, in progress, blocked, done, unclear.
5. Generate structured JSONL outputs for actions, risks, decisions, issues, and requirements.

### Phase 3: Add LLM Extraction

1. Process messages in small date/source batches.
2. Ask the LLM for strict JSON records with evidence IDs.
3. Validate LLM output against schemas.
4. Fall back to rule-based extraction when LLM output is invalid.
5. Keep fact, inference, recommendation, and open question separate.

### Phase 4: Persistent Memory and Reconciliation

1. Stop treating every ingest as a full overwrite.
2. Add stable IDs for tasks, risks, and decisions.
3. Match new evidence to existing memory records.
4. Add supersession notes when information changes.
5. Add PM review fields.

### Phase 5: Reporting MVP

1. Generate daily reports from recent messages plus open memory.
2. Generate weekly summaries grouped by workstream.
3. Generate cross-group reports that identify dependencies and contradictions.
4. Add "forgotten tasks" based on stale open actions.
5. Add report metadata validation.

### Phase 6: Near Real-Time Readiness

1. Harden Google Sheet import.
2. Add webhook signature verification.
3. Store live events safely.
4. Add consent and retention configuration.
5. Test in a non-production LINE group.
6. Only then connect live groups.

## 7. Suggested Development Roadmap

### Short Term: 1-2 Weeks

- Run and verify the current pipeline on approved exports.
- Fix Thai encoding/display issues in generated documentation if needed.
- Add schema validation tests.
- Build `data/evidence_index.json`.
- Improve keyword coverage based on real false positives and false negatives.
- Add structured JSONL outputs for extracted candidates.
- Add unit tests for action/risk/decision extraction.

### Medium Term: 3-6 Weeks

- Add LLM extraction with strict JSON schemas.
- Add Thai relative-date and deadline extraction.
- Add owner/status inference.
- Add cross-group correlation by workstream, source group, date, and entity.
- Add task reconciliation across multiple ingests.
- Add PM review workflow in markdown or CSV.
- Add weekly and cross-group reports.

### Longer Term: 2-3 Months

- Add secure live ingestion from LINE via Google Apps Script or a backend webhook.
- Add access control and retention policies.
- Add vector search or hybrid retrieval for historical lookup.
- Add entity memory for people, organizations, locations, assets, and systems.
- Add alerting for stale blockers and forgotten tasks.
- Add optional dashboard only after the markdown workflow is useful and trusted.

### Mature Product Direction

- Multi-project support.
- Configurable workstreams per organization.
- Thai-first PM assistant interface.
- Report approval and publishing workflow.
- Integration with Google Drive, email, LINE Notify or LINE Messaging API, project trackers, and document repositories.
- Continuous improvement loop from PM corrections.

## 8. How `AGENTS.md`, `wiki/`, `prompts/`, and `schemas/` Work Together

These four areas form the intended operating system of the repository.

`AGENTS.md` defines behavior.

It tells the AI agent what the system is for, what principles cannot be violated, what the MVP scope is, how evidence should work, which topics to classify, and how wiki/report maintenance should happen.

`prompts/` starts the agent.

`prompts/codex-start-prompt.md` is the operational launch prompt. It tells Codex to read `AGENTS.md`, run the local import MVP, generate reports/wiki pages, use Thai, redact sensitive data, preserve raw sources, and avoid premature dashboard or live bot work.

`schemas/` defines data contracts.

Schemas specify what normalized messages, action items, risks, decisions, and report metadata should look like. They are the bridge between messy chat text and reliable project-management data.

`wiki/` stores persistent memory.

The wiki is where extracted knowledge becomes durable. Instead of asking an LLM to rediscover the whole project from raw chat every time, the system updates pages for groups, topics, timelines, action items, risks, and decisions.

The intended loop is:

```text
AGENTS.md sets the rules
  -> prompts/ starts the workflow
  -> scripts/ parse and extract records
  -> schemas/ validate structure
  -> wiki/ stores project memory
  -> reports/ communicate status
  -> PM review improves the next run
```

## 9. Beginner-Friendly Explanation of How This System Should Operate

Imagine a project team coordinates mostly in LINE. Important work gets buried in chat:

- someone asks another person to fix something
- a deadline is mentioned
- a camera or IoT sensor stops working
- a stakeholder requests a document
- a decision is made informally
- a blocker appears in one group but affects another group

This system acts like a careful project secretary.

First, it receives exported LINE chat files. It does not edit the original files. Those original files stay in `raw/` as the audit source.

Next, it converts every chat message into a standard format. Each message gets a stable ID like:

```text
example-group:000042
```

That ID is important because every report should be able to point back to evidence.

Then the system looks for useful project signals:

- Is this message about CCTV?
- Is it about IoT?
- Is someone asking for action?
- Is there a risk or blocker?
- Did the team make a decision?

Right now, it does this mostly with keyword rules. In the future, an LLM should help understand more subtle Thai language and project context.

After that, the system writes two types of output.

The first output is reports. Reports are for people who need a quick project status summary.

Examples:

- initial project brief
- open actions report
- daily report
- weekly report
- cross-group dependency report

The second output is the wiki. The wiki is the project memory. It keeps pages for:

- each LINE group
- each topic/workstream
- action items
- risks
- decisions
- timeline

Over time, this wiki should become the place where the AI and the PM can answer questions like:

- What tasks are still open?
- Which risks have no owner?
- What decision did we make about the dashboard?
- Which LINE group mentioned this blocker first?
- Has anyone confirmed that this issue was fixed?
- Are two groups saying contradictory things?

The key idea is that LINE chat is noisy and temporary, but project memory should be structured and persistent.

## Key Technical Risks

1. Heuristic extraction will miss many Thai task patterns.
2. Keyword matching can create false positives.
3. Generated wiki pages may overwrite manual corrections unless reconciliation is added.
4. Real chat logs may contain personal data or secrets.
5. Live bot ingestion creates governance and consent obligations.
6. Cross-group correlation requires entity resolution, not just topic tags.
7. Reports may be trusted too much unless they clearly separate facts, inferences, recommendations, and open questions.

## Recommended Next Developer Tasks

1. Add schema validation for normalized messages.
2. Add a complete evidence index.
3. Add structured JSONL outputs for actions, risks, decisions, issues, and requirements.
4. Add Thai deadline and status extraction.
5. Add PM review fields and prevent overwriting reviewed wiki records.
6. Add LLM extraction behind validated JSON schemas.
7. Add cross-group dependency report generation.
8. Add forgotten-task detection using stale open actions.
9. Harden privacy and consent before any live LINE ingestion.

## Summary

The repository is a strong logic-only starter kit for a Thai LINE-based AI project secretary. It already has a sensible local pipeline, privacy principles, evidence references, markdown wiki generation, first-pass reports, and tests.

The system is not yet a full AI project manager. Its current intelligence is mostly deterministic parsing and keyword-based classification. The next major milestone is to add validated structured extraction, persistent state reconciliation, and LLM-assisted Thai project understanding while preserving auditability and consent.
