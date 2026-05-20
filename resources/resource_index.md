# Project Resource Index

ไฟล์นี้เป็นสารบัญทรัพยากรหลักของระบบ AI Project Secretary สำหรับช่วยให้ developer, PM, หรือผู้ใช้งานใหม่รู้ว่าไฟล์สำคัญอยู่ที่ไหน และควรเปิดไฟล์ใดก่อน

## Quick Start

| Resource                 | Purpose                              | Link                                                      |
| ------------------------ | ------------------------------------ | --------------------------------------------------------- |
| Project operating manual | คู่มือหลักของ agent และหลักการทำงาน  | [AGENTS.md](../AGENTS.md)                                 |
| README                   | วิธีเริ่มใช้งาน repo                 | [README.md](../README.md)                                 |
| First-run checklist      | Checklist สำหรับ run ครั้งแรก        | [CODEX_CHECKLIST.md](../CODEX_CHECKLIST.md)               |
| Logic-only handoff       | วิธีส่งต่อ logic โดยไม่ส่งข้อมูลจริง | [HANDOFF_LOGIC_ONLY.md](../HANDOFF_LOGIC_ONLY.md)         |
| Codex start prompt       | Prompt สำหรับเริ่ม workflow ใน Codex | [codex-start-prompt.md](../prompts/codex-start-prompt.md) |

## Reports

| Report                  | Purpose                                                | Link                                                                |
| ----------------------- | ------------------------------------------------------ | ------------------------------------------------------------------- |
| Executive summary       | สรุปภาพรวมสำหรับผู้บริหาร                              | [executive_summary.md](../reports/executive_summary.md)             |
| Executive work overview | ภาพรวมงานจาก wiki แยกตามหัวข้อ พร้อมงานค้างและ next actions | [executive_work_overview.md](../Overview/executive_work_overview.md) |
| Initial project brief   | First-pass brief จาก LINE exports ทั้งหมด              | [initial-project-brief.md](../reports/initial-project-brief.md)     |
| Open actions first pass | รายการ action/risk/decision เบื้องต้นจาก heuristic     | [open-actions-first-pass.md](../reports/open-actions-first-pass.md) |
| Pending tasks           | งานค้าง, owner ที่อนุมาน, next actions                 | [pending_tasks.md](../reports/pending_tasks.md)                     |
| Project timeline        | ลำดับเหตุการณ์, schedule, milestone                    | [project_timeline.md](../reports/project_timeline.md)               |
| Decision log            | candidate decisions และผลกระทบ                         | [decision_log.md](../reports/decision_log.md)                       |
| Issues and blockers     | blockers, risks, dependencies, escalation              | [issues_and_blockers.md](../reports/issues_and_blockers.md)         |
| Cross-group analysis    | วิเคราะห์ประเด็นที่เชื่อมกันระหว่างหลาย LINE groups    | [cross_group_analysis.md](../reports/cross_group_analysis.md)       |
| Knowledge map           | แผนที่ความรู้ของ project/components/teams/dependencies | [knowledge_map.md](../reports/knowledge_map.md)                     |
| System analysis         | วิเคราะห์ architecture และ roadmap ของระบบ             | [system_analysis.md](../reports/system_analysis.md)                 |

## Wiki / Project Memory

| Resource | Purpose | Link |
|---|---|---|
| Wiki index | หน้า index หลักของ project memory | [wiki/index.md](../wiki/index.md) |
| Control room | จุดรวม navigation, reports, Obsidian Bases | [wiki/control-room.md](../wiki/control-room.md) |
| Timeline | timeline ที่ generate จาก evidence | [wiki/timeline.md](../wiki/timeline.md) |
| Wiki log | log การ ingest/generate wiki | [wiki/log.md](../wiki/log.md) |
| Group pages | สรุปตาม LINE group/source | [wiki/groups/](../wiki/groups/) |
| Topic pages | สรุปตาม workstream/topic | [wiki/topics/](../wiki/topics/) |
| Action item pages | candidate action items พร้อม frontmatter | [wiki/action-items/](../wiki/action-items/) |
| Risk pages | candidate risks พร้อม frontmatter | [wiki/risks/](../wiki/risks/) |
| Decision pages | candidate decisions พร้อม frontmatter | [wiki/decisions/](../wiki/decisions/) |
| Obsidian Bases | table views สำหรับ actions, risks, decisions | [wiki/bases/](../wiki/bases/) |

## Raw Sources

| Resource | Purpose | Link |
|---|---|---|
| LINE exports | raw LINE `.txt` exports; ห้ามแก้ไฟล์ต้นฉบับ | [raw/line-exports/](../raw/line-exports/) |
| LINE logs | CSV/Google Sheet exported logs | [raw/line-logs/](../raw/line-logs/) |
| Meeting notes | notes จากประชุม | [raw/meeting-notes/](../raw/meeting-notes/) |
| Documents | เอกสารประกอบโครงการ | [raw/documents/](../raw/documents/) |

## Data Outputs

| Resource | Purpose | Link |
|---|---|---|
| Normalized messages | JSONL messages หลัง parse จาก LINE exports | [data/normalized_messages.jsonl](../data/normalized_messages.jsonl) |
| Parsed summary | จำนวน message/source/date range และ skipped sources | [data/parsed_summary.json](../data/parsed_summary.json) |
| Daily ingest state | state ของ daily ingest runner ถ้ามีการ run | [data/daily_ingest_state.json](../data/daily_ingest_state.json) |

## Scripts

| Script | Purpose | Link |
|---|---|---|
| Parser | parse LINE `.txt`, CSV, `.gsheet` เป็น normalized JSONL | [parse_line_exports.py](../scripts/parse_line_exports.py) |
| First-pass generator | generate reports/wiki ชุดแรก | [generate_first_pass.py](../scripts/generate_first_pass.py) |
| Intelligence report generator | generate executive reports แบบวิเคราะห์ข้ามกลุ่ม | [generate_intelligence_reports.py](../scripts/generate_intelligence_reports.py) |
| Daily ingest runner | run parser + generator วันละครั้ง | [run_daily_ingest.py](../scripts/run_daily_ingest.py) |
| Common utilities | keyword rules, redaction, topic/action/risk/decision helpers | [common.py](../scripts/common.py) |
| Redaction utility | redact sensitive data จาก text file | [redact_sensitive.py](../scripts/redact_sensitive.py) |

## Schemas

| Schema | Purpose | Link |
|---|---|---|
| Line message schema | contract สำหรับ normalized LINE message | [line_message.schema.json](../schemas/line_message.schema.json) |
| Action item schema | contract สำหรับ action item | [action_item.schema.json](../schemas/action_item.schema.json) |
| Risk schema | contract สำหรับ risk | [risk.schema.json](../schemas/risk.schema.json) |
| Decision schema | contract สำหรับ decision | [decision.schema.json](../schemas/decision.schema.json) |
| Report schema | contract สำหรับ report metadata | [report.schema.json](../schemas/report.schema.json) |

## Documentation

| Doc | Purpose | Link |
|---|---|---|
| Project secretary concept | อธิบาย concept ว่าระบบนี้ไม่ใช่แค่ chat summarizer | [project-secretary-concept.md](../docs/project-secretary-concept.md) |
| Privacy and consent | หลัก privacy/consent ก่อนใช้ live LINE bot | [privacy-and-consent.md](../docs/privacy-and-consent.md) |
| Google Sheet import | วิธี import `.gsheet` / CSV จาก Google Sheets | [google-sheet-import.md](../docs/google-sheet-import.md) |
| System analysis | technical analysis สำหรับ developer | [system_analysis.md](../docs/system_analysis.md) |

## Integrations

| Resource | Purpose | Link |
|---|---|---|
| Google Apps Script LINE webhook | ตัวอย่าง webhook สำหรับ LINE -> Google Sheet | [google-apps-script-line-webhook.gs](../integrations/google-apps-script-line-webhook.gs) |
| LINE consent notice | ข้อความ consent ก่อนเอา bot เข้า LINE group จริง | [line-consent-notice.md](../integrations/line-consent-notice.md) |

## Tests

| Resource | Purpose | Link |
|---|---|---|
| Test folder | unit tests ทั้งหมด | [tests/](../tests/) |
| Parser tests | tests สำหรับ parser และ Google Sheet URL | [test_parse_line_exports.py](../tests/test_parse_line_exports.py) |
| Common tests | tests สำหรับ slug/topic/redaction/rule false positives | [test_common.py](../tests/test_common.py) |
| First-pass tests | tests สำหรับ reports, evidence, redaction, Obsidian Bases | [test_generate_first_pass.py](../tests/test_generate_first_pass.py) |
| Daily ingest tests | tests สำหรับ daily ingest state | [test_run_daily_ingest.py](../tests/test_run_daily_ingest.py) |

## Main Commands

```bash
python -m unittest discover tests
python scripts/parse_line_exports.py --input raw/line-exports --output data
python scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .
python scripts/generate_intelligence_reports.py
```

## Notes

- Raw LINE exports ใน `raw/line-exports/` เป็น source of truth และไม่ควรถูกแก้ไขโดยตรง
- Reports และ wiki เป็น generated outputs ควร review ก่อนแชร์นอกทีม
- Evidence ID เช่น `[core-team_-digital-t:003661]` ใช้ย้อนกลับไปหา source message ได้จาก normalized data
- ถ้าจะใช้ live LINE bot ต้องอ่าน [privacy-and-consent.md](../docs/privacy-and-consent.md) และ [line-consent-notice.md](../integrations/line-consent-notice.md) ก่อนเสมอ
