# Project Secretary LINE Wiki Skill

Use this skill to turn approved LINE exports, meeting notes, and project coordination logs into an auditable markdown project wiki and management reports.

## Core Principles

- Require consent before using any live LINE bot or live group capture.
- Keep raw source files immutable and private.
- Do not include raw LINE chat in public demos, reusable packages, or handoff bundles unless explicitly approved.
- Redact passwords, API keys, tokens, phone numbers, and private credentials in generated outputs.
- Separate facts, inferences, recommendations, and open questions.
- Attach evidence references to important claims using message ids such as `[group-slug:000042]`.
- Prefer a simple local markdown/wiki workflow before adding dashboards, databases, or live automation.
- Use Thai for management reports by default, while preserving official English terms.

## Inputs

Place approved source files in these folders when running a real project:

```text
raw/line-exports/      LINE .txt exports
raw/line-logs/         CSV or Google Sheet exports
raw/meeting-notes/     meeting notes
raw/documents/         supporting project documents
```

Do not edit raw source files in place.

## Processing Flow

1. Parse LINE exports or CSV-like logs into normalized messages.
2. Store normalized output in `data/normalized_messages.jsonl`.
3. Build evidence metadata in `data/parsed_summary.json`.
4. Classify messages into workstream topics.
5. Extract action items, risks, and decisions.
6. Update markdown wiki pages under `wiki/`.
7. Generate current reports under `reports/`.
8. Review outputs manually before sharing outside the authorized team.

## Commands

```bash
python3 scripts/parse_line_exports.py --input raw/line-exports --output data
python3 scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .
python3 -m unittest discover tests
```

## Default Topics

- `cctv-camera-network`: CCTV, camera feed, RTSP, firewall, port forwarding, ONVIF.
- `iot-pm-cm-sla`: IoT, sensors, PM, CM, SLA, battery, offline devices, monitoring accounts.
- `bim-3d-model`: BIM, Revit, point cloud, LOD, model alignment, digital twin geometry.
- `dashboard-web-api`: dashboard, website, API, database, frontend, backend, deployment, QA.
- `vr-command-center`: VR, virtual command center, EXE, APK, prototype, vendor delivery.
- `stakeholder-coordination`: agencies, executives, communities, site coordination, official letters.
- `commercial-contract-admin`: quotation, PO, contract, billing, invoices, payment, acceptance.

## Report Expectations

Management reports should include:

- executive summary
- key events
- action items
- decisions and agreements
- risks and blockers
- stakeholder or community issues
- clarification questions
- suggested next steps
- evidence references

## Live LINE Bot Gate

Only enable live bot ingestion after:

- the group has received a visible consent notice
- authorized report viewers are defined
- retention, deletion, and export policies are defined
- raw log storage is private
- webhook is tested in a non-production group
- generated reports are checked for redaction quality

Use `integrations/line-consent-notice.md` and `integrations/google-apps-script-line-webhook.gs` as starting templates.
