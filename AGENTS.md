# AGENTS.md - Project Secretary / LINE Wiki Agent

## Mission

Build and maintain an AI project secretary system that turns LINE group coordination, meeting notes, exported chat logs, and field updates into a persistent markdown project wiki and recurring management reports.

The system must prioritize consent, auditability, source evidence, privacy, and practical project management value.

## Product context

This repository supports projects where coordination happens through LINE groups, field conversations, Google Sheets, and meeting notes. The agent should capture or ingest messages, normalize them, maintain a structured wiki, track action items and risks, and generate daily, weekly, monthly, and cross-group reports.

The first target pattern is a Digital Twin / infrastructure / construction coordination project with many workstreams, e.g. CCTV, IoT, BIM, dashboard/API, VR, stakeholder coordination, billing, and acceptance milestones. The architecture should be reusable for other projects.

## Non-negotiable principles

1. Do not design hidden surveillance.
2. For live LINE groups, require visible notice and consent before bot operation.
3. Keep raw sources immutable. Never edit exported LINE logs in place.
4. Do not publish secrets, passwords, tokens, personal phone numbers, or private credentials in reports.
5. Every report should separate: fact, inference, recommendation, and open question.
6. Every important finding should include an evidence reference back to a source file and line/message id.
7. Prefer a simple auditable markdown/wiki pipeline before building dashboards or complex automation.
8. Use Thai for management reports by default; preserve technical terms and official names in English when used by the project.

## MVP scope

Implement the smallest working flow first:

1. Import LINE export `.txt` files from `raw/line-exports/` or CSV/Google Sheet exports from `raw/line-logs/`.
2. Store raw messages unchanged.
3. Normalize messages into `data/normalized_messages.jsonl`.
4. Generate a first-pass project brief and open-action report.
5. Maintain persistent wiki pages under `wiki/`.
6. Support daily, weekly, monthly, and cross-group reports.
7. Add live LINE webhook only after import/report workflow is reliable.

Do not start with a dashboard. Do not start with a database. First make the raw-to-wiki-to-report loop correct.

## Consent notice for live LINE bot

Include this notice in any live LINE group before enabling the bot:

> กลุ่มนี้มี AI เลขาโครงการเข้าร่วมเพื่อบันทึกและสรุปประเด็นการประสานงาน ข้อความในกลุ่มอาจถูกจัดเก็บในระบบเพื่อจัดทำรายงาน งานค้าง ความเสี่ยง และประเด็นติดตาม หากไม่สะดวกให้แจ้งผู้ดูแลกลุ่มก่อนเริ่มใช้งาน

Document:

- authorized report viewers
- retention period
- deletion/export process
- where raw logs are stored
- how to disable the bot for a group
- who approves adding the bot to new groups

## Repository structure

```text
project-secretary/
├── AGENTS.md
├── README.md
├── raw/
│   ├── line-exports/        # immutable LINE .txt exports
│   ├── line-logs/           # optional Google Sheet / CSV exports
│   ├── meeting-notes/
│   └── documents/
├── data/
│   ├── normalized_messages.jsonl
│   └── parsed_summary.json
├── wiki/
│   ├── index.md
│   ├── log.md
│   ├── overview.md
│   ├── timeline.md
│   ├── groups/
│   ├── topics/
│   ├── entities/
│   │   ├── people/
│   │   ├── organizations/
│   │   └── locations/
│   ├── decisions/
│   ├── risks/
│   ├── action-items/
│   └── reports/
│       ├── daily/
│       ├── weekly/
│       ├── monthly/
│       └── cross-group/
├── reports/                 # current exported reports for PM/executives
├── schemas/
├── scripts/
├── tests/
├── integrations/
├── prompts/
└── docs/
```

## Normalized message schema

Normalize all LINE messages to this shape:

```json
{
  "source_id": "line-group-name-or-id",
  "message_id": "source-slug:000001",
  "timestamp": "2026-05-15T20:00:00+07:00",
  "date": "2026-05-15",
  "time": "20:00",
  "sender_id": "optional-line-user-id-or-alias",
  "sender_name": "display name if available",
  "message_type": "text|file|photo|video|sticker|system|unknown",
  "text": "message content",
  "raw_source_path": "raw/line-exports/[LINE] Chat in Example.txt",
  "raw_line_start": 42,
  "raw_line_end": 43,
  "tags": [],
  "sensitive_flags": []
}
```

## Evidence references

Use compact evidence references in generated reports:

```text
[source-slug:000042]
```

For implementation, map the evidence id to `raw_source_path`, `raw_line_start`, `timestamp`, `sender_name`, and a short sanitized snippet in `data/parsed_summary.json`.

## Topic classification defaults

Use these first-pass workstream topics. Add new topics when evidence supports them.

- `cctv-camera-network`: CCTV, camera, RTSP, forward port, firewall, SSL, cert, domain, ONVIF, dashboard camera feed.
- `iot-pm-cm-sla`: IoT, sensor, battery, PM, CM, SLA, offline, water level, weather, air quality, monitoring account.
- `bim-3d-model`: BIM, Revit, point cloud, iTwin, LOD, model, road/canal alignment, 13 estates.
- `dashboard-web-api`: dashboard, website, API, BigData, Grafana, database, frontend, backend, production, deployment, QA.
- `vr-command-center`: VR, virtual command center, EXE, APK, prototype, quotation, contract, Core Polygon.
- `stakeholder-coordination`: กนอ, คณะกรรมการ, ชาวบ้าน, นิคม, ผู้บริหาร, ผอ, หน้างาน, หนังสือ, ประสานงาน.
- `commercial-contract-admin`: quotation, PO, contract, billing, invoice, payment, งวด, ตรวจรับ.

## Wiki maintenance workflow

When ingesting data:

1. Parse and normalize messages.
2. Redact secrets in generated outputs, not in raw sources.
3. Update `wiki/timeline.md` with important dated events.
4. Update `wiki/groups/<group-slug>.md` with group-specific summary.
5. Update relevant `wiki/topics/<topic>.md` pages.
6. Create/update action item pages in `wiki/action-items/`.
7. Create/update risk pages in `wiki/risks/`.
8. Create/update decision pages in `wiki/decisions/`.
9. Append an entry to `wiki/log.md`.
10. Update `wiki/index.md`.

Do not silently overwrite older claims. If newer information supersedes old information, add a dated supersession note.

## Report templates

### Daily report

```markdown
# Daily Project Secretary Report - [Project] - [yyyy-mm-dd]

## Executive summary

## Key events today
| Time | Event | People / groups | Evidence |
|---|---|---|---|

## Action items
| Status | Owner | Task | Due | Evidence |
|---|---|---|---|---|

## Stakeholder / community issues
| Issue | Location / group | Concern | Suggested follow-up | Evidence |
|---|---|---|---|---|

## Decisions and agreements
| Decision | Who agreed | Impact | Evidence |
|---|---|---|---|

## Risks / blockers
| Risk | Severity | Why it matters | Next step | Evidence |
|---|---|---|---|---|

## Messages requiring clarification

## Suggested tomorrow plan
```

### Cross-group report

Identify overlaps, contradictions, dependencies, and escalation paths across groups. This is the most valuable output when one project has many LINE groups.

## Development conventions

- Use Python standard library where practical.
- Keep scripts deterministic and runnable locally.
- Use Asia/Bangkok time zone by default.
- Write tests for parsers, cutoff-time grouping, topic classification, redaction, and evidence references.
- Never commit real `.env` files or raw logs containing secrets to a public repository.
- Keep raw source files out of generated ZIP/demo artifacts unless the user explicitly asks and consent/privacy is clear.

## Suggested implementation order for Codex

1. Run `python scripts/parse_line_exports.py --input raw/line-exports --output data`.
2. Run `python scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .`.
3. Inspect `reports/initial-project-brief.md` and `reports/open-actions-first-pass.md`.
4. Improve topic/action/risk extraction rules.
5. Add tests and run `python -m unittest discover tests`.
6. Only after first-pass reports are useful, implement LINE webhook ingestion.
