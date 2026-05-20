#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List

from common import TOPIC_KEYWORDS, ensure_dir, is_action_like, is_decision_like, is_risk_like, redact, short_snippet

BANGKOK = timezone(timedelta(hours=7))

TOPIC_THAI = {
    "cctv-camera-network": "CCTV / กล้อง / Network",
    "iot-pm-cm-sla": "IoT / PM-CM / SLA",
    "bim-3d-model": "BIM / 3D Model",
    "dashboard-web-api": "Dashboard / Web / API",
    "vr-command-center": "VR Command Center",
    "stakeholder-coordination": "Stakeholder Coordination",
    "commercial-contract-admin": "Commercial / Contract / Admin",
}


def topic_label(topic: str) -> str:
    return TOPIC_THAI.get(topic, topic)


def thai_join(items: List[str]) -> str:
    if not items:
        return "ยังไม่พบ workstream ที่ชัดเจน"
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " และ " + items[-1]


def load_messages(path: Path) -> List[Dict]:
    out = []
    if not path.exists():
        return out
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def evidence(msg: Dict) -> str:
    return f"[{msg.get('message_id', '')}]"


def write(path: Path, content: str) -> None:
    ensure_dir(path.parent)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def clean_generated_markdown(folder: Path) -> None:
    ensure_dir(folder)
    for path in folder.glob("*.md"):
        path.unlink()


def note_slug(prefix: str, msg: Dict) -> str:
    message_id = re.sub(r"[^A-Za-z0-9_-]+", "-", msg.get("message_id", "item")).strip("-")
    return f"{prefix}-{message_id}".lower()


def yaml_scalar(value: str) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def yaml_list(values: List[str]) -> List[str]:
    return [f"  - {yaml_scalar(v)}" for v in values]


def frontmatter(fields: Dict[str, object]) -> str:
    lines = ["---"]
    for key, value in fields.items():
        if isinstance(value, list):
            lines.append(f"{key}:")
            lines.extend(yaml_list([str(v) for v in value]))
        elif value is None:
            lines.append(f"{key}:")
        else:
            lines.append(f"{key}: {yaml_scalar(str(value))}")
    lines.append("---")
    return "\n".join(lines)


def top_messages(messages: List[Dict], predicate, limit=25) -> List[Dict]:
    found = [m for m in messages if predicate(m.get("text", "")) and m.get("message_type") == "text"]
    # Prefer messages with tags and longer useful text.
    found.sort(key=lambda m: (len(m.get("tags", [])), len(m.get("text", ""))), reverse=True)
    return found[:limit]


def primary_topic(msg: Dict) -> str:
    return msg.get("tags", ["uncategorized"])[0] if msg.get("tags") else "uncategorized"


def action_priority(msg: Dict) -> str:
    return "A" if any(t in msg.get("tags", []) for t in ["cctv-camera-network", "iot-pm-cm-sla", "dashboard-web-api"]) else "B"


def risk_severity(msg: Dict) -> str:
    text = msg.get("text", "").lower()
    return "high" if any(w in text for w in ["ไม่ทัน", "เสีย", "offline", "ออฟไลน์", "เข้าไม่ได้", "ไม่ขึ้น"]) else "medium"


def item_title(kind: str, msg: Dict, limit: int = 72) -> str:
    return f"{kind}: {short_snippet(msg.get('text', ''), limit)}"


def item_body(kind: str, msg: Dict) -> str:
    topic = primary_topic(msg)
    lines = [f"# {item_title(kind, msg)}", ""]
    lines.append("## Summary")
    lines.append("")
    lines.append(short_snippet(msg.get("text", ""), 300))
    lines.append("")
    lines.append("## Evidence")
    lines.append("")
    lines.append(f"- Evidence: {evidence(msg)}")
    lines.append(f"- Source: `{msg.get('source_id', '')}`")
    lines.append(f"- Date/time: {msg.get('date', '')} {msg.get('time', '')}")
    lines.append(f"- Sender: {redact(msg.get('sender_name', ''))}")
    lines.append(f"- Workstream: {TOPIC_THAI.get(topic, topic)}")
    lines.append(f"- Raw source: `{msg.get('raw_source_path', '')}` lines {msg.get('raw_line_start', '')}-{msg.get('raw_line_end', '')}")
    lines.append("")
    lines.append("## PM notes")
    lines.append("")
    lines.append("- Owner/status/due date should be verified by PM.")
    return "\n".join(lines)


def write_item_note(root: Path, folder: str, filename: str, metadata: Dict[str, object], body: str) -> None:
    write(root / "wiki" / folder / f"{filename}.md", frontmatter(metadata) + "\n\n" + body)


def make_action_item_pages(messages: List[Dict], root: Path) -> None:
    folder = root / "wiki" / "action-items"
    clean_generated_markdown(folder)
    for msg in top_messages(messages, is_action_like, limit=80):
        topic = primary_topic(msg)
        write_item_note(
            root,
            "action-items",
            note_slug("action", msg),
            {
                "type": "action-item",
                "status": "open",
                "priority": action_priority(msg),
                "owner": redact(msg.get("sender_name", "")),
                "due": None,
                "workstream": TOPIC_THAI.get(topic, topic),
                "source_id": msg.get("source_id", ""),
                "evidence": evidence(msg),
                "date": msg.get("date", ""),
                "tags": ["project-secretary", "action-item", topic],
            },
            item_body("Action", msg),
        )


def make_risk_pages(messages: List[Dict], root: Path) -> None:
    folder = root / "wiki" / "risks"
    clean_generated_markdown(folder)
    for msg in top_messages(messages, is_risk_like, limit=80):
        topic = primary_topic(msg)
        write_item_note(
            root,
            "risks",
            note_slug("risk", msg),
            {
                "type": "risk",
                "status": "open",
                "severity": risk_severity(msg),
                "owner": redact(msg.get("sender_name", "")),
                "workstream": TOPIC_THAI.get(topic, topic),
                "source_id": msg.get("source_id", ""),
                "evidence": evidence(msg),
                "date": msg.get("date", ""),
                "tags": ["project-secretary", "risk", topic],
            },
            item_body("Risk", msg),
        )


def make_decision_pages(messages: List[Dict], root: Path) -> None:
    folder = root / "wiki" / "decisions"
    clean_generated_markdown(folder)
    for msg in top_messages(messages, is_decision_like, limit=80):
        topic = primary_topic(msg)
        write_item_note(
            root,
            "decisions",
            note_slug("decision", msg),
            {
                "type": "decision",
                "status": "candidate",
                "owner": redact(msg.get("sender_name", "")),
                "workstream": TOPIC_THAI.get(topic, topic),
                "source_id": msg.get("source_id", ""),
                "evidence": evidence(msg),
                "date": msg.get("date", ""),
                "tags": ["project-secretary", "decision", topic],
            },
            item_body("Decision", msg),
        )


def make_obsidian_bases(root: Path) -> None:
    base_dir = root / "wiki" / "bases"
    ensure_dir(base_dir)
    bases = {
        "open-actions.base": """filters:
  and:
    - 'file.inFolder("wiki/action-items")'
    - 'status != "done"'
properties:
  status:
    displayName: Status
  priority:
    displayName: Priority
  owner:
    displayName: Owner
  due:
    displayName: Due
  workstream:
    displayName: Workstream
  evidence:
    displayName: Evidence
views:
  - type: table
    name: Open Actions
    order:
      - file.name
      - status
      - priority
      - owner
      - due
      - workstream
      - evidence
""",
        "risks.base": """filters:
  and:
    - 'file.inFolder("wiki/risks")'
    - 'status != "closed"'
properties:
  status:
    displayName: Status
  severity:
    displayName: Severity
  owner:
    displayName: Owner
  workstream:
    displayName: Workstream
  evidence:
    displayName: Evidence
views:
  - type: table
    name: Risks
    order:
      - file.name
      - status
      - severity
      - owner
      - workstream
      - evidence
""",
        "decisions.base": """filters:
  and:
    - 'file.inFolder("wiki/decisions")'
properties:
  status:
    displayName: Status
  owner:
    displayName: Owner
  workstream:
    displayName: Workstream
  evidence:
    displayName: Evidence
views:
  - type: table
    name: Decisions
    order:
      - file.name
      - status
      - owner
      - workstream
      - evidence
""",
    }
    for name, content in bases.items():
        write(base_dir / name, content)


def make_control_room(root: Path) -> None:
    lines = [
        "# Project Control Room",
        "",
        "## Bases",
        "",
        "- [[bases/open-actions.base|Open Actions]]",
        "- [[bases/risks.base|Risks]]",
        "- [[bases/decisions.base|Decisions]]",
        "",
        "## Reports",
        "",
        "- [Initial project brief](../reports/initial-project-brief.md)",
        "- [Open actions first pass](../reports/open-actions-first-pass.md)",
        "",
        "## Wiki",
        "",
        "- [[index|Project Wiki Index]]",
        "- [[timeline|Timeline]]",
    ]
    write(root / "wiki" / "control-room.md", "\n".join(lines))


def make_initial_brief(messages: List[Dict]) -> str:
    total = len(messages)
    sources = Counter(m["source_id"] for m in messages)
    topics = Counter(t for m in messages for t in m.get("tags", []))
    dates = sorted({m["date"] for m in messages if m.get("date")})
    date_range = f"{dates[0]} ถึง {dates[-1]}" if dates else "ไม่พบวันที่"

    lines = []
    lines.append("# Initial Project Brief - AI Project Secretary")
    lines.append("")
    lines.append("## Executive summary")
    lines.append("")
    lines.append(f"วิเคราะห์ข้อความเบื้องต้นจำนวน **{total:,} ข้อความ** จาก **{len(sources)} กลุ่ม/แหล่งข้อมูล** ครอบคลุมช่วง **{date_range}**")
    lines.append("")
    found_workstreams = thai_join([topic_label(topic) for topic, _count in topics.most_common()])
    lines.append(f"ระบบพบว่าโครงการควรถูกจัดการเป็นหลาย workstream ที่เชื่อมโยงกัน ไม่ใช่สรุปแชตแยกกลุ่มอย่างเดียว โดย workstream หลักที่พบจากข้อมูลชุดนี้คือ {found_workstreams}")
    lines.append("")

    lines.append("## Workstreams found")
    lines.append("")
    lines.append("| Workstream | Message hits | Meaning for PM |")
    lines.append("|---|---:|---|")
    for topic, count in topics.most_common():
        meaning = {
            "cctv-camera-network": "ต้องมี tracker ราย site เรื่องข้อมูลกล้อง, RTSP, firewall, cert/domain และภาพขึ้นระบบ",
            "iot-pm-cm-sla": "ต้องปิด loop ซ่อม/PM ให้ตรวจสอบค่าได้จริงผ่าน monitoring และมีหลักฐานปิดงาน",
            "bim-3d-model": "ต้องคุม version, reference, comment และ decision rules เช่น Revit/point cloud/รูปภาพ",
            "dashboard-web-api": "ต้องแยก incident ว่าเสียที่ hardware, backend/API, หรือ frontend/dashboard",
            "vr-command-center": "ควรแยกเป็น workstream มี timeline, prototype, feedback และ acceptance criteria",
            "stakeholder-coordination": "มีการประสานหลายฝ่าย ต้องมี log ประเด็นและ owner ชัดเจน",
            "commercial-contract-admin": "ต้องติดตาม quotation, PO, สัญญา, งวด, ตรวจรับ และ payment dependency",
        }.get(topic, "ตรวจสอบเพิ่มเติม")
        lines.append(f"| {TOPIC_THAI.get(topic, topic)} | {count:,} | {meaning} |")
    lines.append("")

    lines.append("## Source groups")
    lines.append("")
    lines.append("| Source | Messages |")
    lines.append("|---|---:|")
    for src, count in sources.most_common():
        lines.append(f"| `{src}` | {count:,} |")
    lines.append("")

    lines.append("## High-signal evidence samples")
    lines.append("")
    samples = []
    for topic in topics:
        for m in messages:
            if topic in m.get("tags", []) and m.get("message_type") == "text" and len(m.get("text", "")) > 20:
                samples.append((topic, m))
                break
    lines.append("| Topic | Date | Sender | Evidence | Snippet |")
    lines.append("|---|---|---|---|---|")
    for topic, m in samples[:20]:
        lines.append(f"| {TOPIC_THAI.get(topic, topic)} | {m.get('date','')} | {redact(m.get('sender_name',''))} | {evidence(m)} | {short_snippet(m.get('text',''), 120)} |")
    lines.append("")

    lines.append("## Recommended next step")
    lines.append("")
    lines.append("ให้ใช้รายงานนี้เป็น first pass แล้วให้ PM ยืนยัน/แก้ชื่อ workstream, owner, และ priority จากนั้นให้ Codex ปรับ extraction rules เพื่อแยก open action, risk, decision และ milestone ให้แม่นขึ้น")
    return "\n".join(lines)


def make_open_actions(messages: List[Dict]) -> str:
    actions = top_messages(messages, is_action_like, limit=40)
    risks = top_messages(messages, is_risk_like, limit=25)
    decisions = top_messages(messages, is_decision_like, limit=20)

    lines = []
    lines.append("# Open Actions / Risks / Decisions - First Pass")
    lines.append("")
    lines.append("> หมายเหตุ: เป็น heuristic first pass จาก keyword ยังต้องให้ PM ตรวจ owner/status อีกครั้ง")
    lines.append("")
    lines.append("## Potential open actions")
    lines.append("")
    lines.append("| Priority | Date | Owner/Sender | Workstream | Task candidate | Evidence |")
    lines.append("|---|---|---|---|---|---|")
    for m in actions:
        topic = primary_topic(m)
        lines.append(f"| {action_priority(m)} | {m.get('date','')} | {redact(m.get('sender_name',''))} | {TOPIC_THAI.get(topic, topic)} | {short_snippet(m.get('text',''), 150)} | {evidence(m)} |")
    lines.append("")

    lines.append("## Potential risks / blockers")
    lines.append("")
    lines.append("| Severity | Date | Workstream | Risk candidate | Evidence |")
    lines.append("|---|---|---|---|---|")
    for m in risks:
        topic = primary_topic(m)
        lines.append(f"| {risk_severity(m)} | {m.get('date','')} | {TOPIC_THAI.get(topic, topic)} | {short_snippet(m.get('text',''), 150)} | {evidence(m)} |")
    lines.append("")

    lines.append("## Potential decisions / agreements")
    lines.append("")
    lines.append("| Date | Workstream | Decision candidate | Evidence |")
    lines.append("|---|---|---|---|")
    for m in decisions:
        topic = primary_topic(m)
        lines.append(f"| {m.get('date','')} | {TOPIC_THAI.get(topic, topic)} | {short_snippet(m.get('text',''), 150)} | {evidence(m)} |")
    return "\n".join(lines)


def make_group_pages(messages: List[Dict], root: Path) -> None:
    by_group: Dict[str, List[Dict]] = defaultdict(list)
    for m in messages:
        by_group[m["source_id"]].append(m)
    for group, msgs in sorted(by_group.items()):
        topics = Counter(t for m in msgs for t in m.get("tags", []))
        dates = sorted({m["date"] for m in msgs if m.get("date")})
        lines = [f"# Group: {group}", ""]
        lines.append(f"Messages: **{len(msgs):,}**")
        if dates:
            lines.append(f"Date range: **{dates[0]} ถึง {dates[-1]}**")
        lines.append("")
        lines.append("## Main topics")
        lines.append("")
        for topic, count in topics.most_common(10):
            lines.append(f"- {TOPIC_THAI.get(topic, topic)}: {count:,} hits")
        lines.append("")
        lines.append("## Evidence samples")
        lines.append("")
        lines.append("| Date | Sender | Snippet | Evidence |")
        lines.append("|---|---|---|---|")
        sample = [m for m in msgs if m.get("message_type") == "text" and m.get("tags")]
        sample.sort(key=lambda m: (len(m.get("tags", [])), len(m.get("text", ""))), reverse=True)
        for m in sample[:20]:
            lines.append(f"| {m.get('date','')} | {redact(m.get('sender_name',''))} | {short_snippet(m.get('text',''), 130)} | {evidence(m)} |")
        write(root / "wiki" / "groups" / f"{group}.md", "\n".join(lines))


def make_topic_pages(messages: List[Dict], root: Path) -> None:
    for topic in TOPIC_THAI:
        msgs = [m for m in messages if topic in m.get("tags", [])]
        if not msgs:
            continue
        senders = Counter(m.get("sender_name", "") for m in msgs if m.get("sender_name"))
        groups = Counter(m.get("source_id", "") for m in msgs if m.get("source_id"))
        lines = [f"# {TOPIC_THAI[topic]}", ""]
        lines.append(f"Message hits: **{len(msgs):,}**")
        lines.append("")
        lines.append("## Where this appears")
        lines.append("")
        for g, count in groups.most_common(10):
            lines.append(f"- `{g}`: {count:,}")
        lines.append("")
        lines.append("## Frequent participants")
        lines.append("")
        for s, count in senders.most_common(10):
            lines.append(f"- {redact(s)}: {count:,}")
        lines.append("")
        lines.append("## Evidence samples")
        lines.append("")
        lines.append("| Date | Group | Sender | Snippet | Evidence |")
        lines.append("|---|---|---|---|---|")
        msgs.sort(key=lambda m: len(m.get("text", "")), reverse=True)
        for m in msgs[:30]:
            lines.append(f"| {m.get('date','')} | `{m.get('source_id','')}` | {redact(m.get('sender_name',''))} | {short_snippet(m.get('text',''), 130)} | {evidence(m)} |")
        write(root / "wiki" / "topics" / f"{topic}.md", "\n".join(lines))


def make_index(messages: List[Dict], root: Path) -> None:
    topics = Counter(t for m in messages for t in m.get("tags", []))
    groups = Counter(m["source_id"] for m in messages)
    lines = ["# Project Wiki Index", ""]
    lines.append("## Reports")
    lines.append("")
    lines.append("- [[control-room|Project Control Room]]")
    lines.append("- [Initial project brief](../reports/initial-project-brief.md)")
    lines.append("- [Open actions first pass](../reports/open-actions-first-pass.md)")
    lines.append("")
    lines.append("## Obsidian Bases")
    lines.append("")
    lines.append("- [[bases/open-actions.base|Open Actions]]")
    lines.append("- [[bases/risks.base|Risks]]")
    lines.append("- [[bases/decisions.base|Decisions]]")
    lines.append("")
    lines.append("## Work queues")
    lines.append("")
    lines.append("- [[action-items/|Action items]]")
    lines.append("- [[risks/|Risks]]")
    lines.append("- [[decisions/|Decisions]]")
    lines.append("")
    lines.append("## Topic pages")
    lines.append("")
    for topic, count in topics.most_common():
        lines.append(f"- [{TOPIC_THAI.get(topic, topic)}](topics/{topic}.md) - {count:,} hits")
    lines.append("")
    lines.append("## Group pages")
    lines.append("")
    for group, count in groups.most_common():
        lines.append(f"- [{group}](groups/{group}.md) - {count:,} messages")
    write(root / "wiki" / "index.md", "\n".join(lines))


def make_timeline(messages: List[Dict], root: Path) -> None:
    by_date: Dict[str, List[Dict]] = defaultdict(list)
    for m in messages:
        if m.get("tags") and m.get("message_type") == "text":
            by_date[m["date"]].append(m)
    lines = ["# Project Timeline", ""]
    for date in sorted(by_date):
        msgs = by_date[date]
        msgs.sort(key=lambda m: len(m.get("text", "")), reverse=True)
        lines.append(f"## {date}")
        for m in msgs[:5]:
            lines.append(f"- {m.get('time','')} {TOPIC_THAI.get(m.get('tags',[None])[0], m.get('tags',[None])[0])}: {short_snippet(m.get('text',''), 140)} {evidence(m)}")
        lines.append("")
    write(root / "wiki" / "timeline.md", "\n".join(lines))


def make_log(messages: List[Dict], root: Path) -> None:
    generated_at = datetime.now(BANGKOK).isoformat(timespec="seconds")
    lines = ["# Wiki Log", "", f"## [{generated_at}] ingest | first-pass LINE export analysis", ""]
    lines.append(f"- Parsed messages: {len(messages):,}")
    lines.append("- Generated initial project brief, open actions first pass, group pages, topic pages, action/risk/decision pages, Obsidian Bases, timeline, and index.")
    write(root / "wiki" / "log.md", "\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate first-pass wiki and reports from normalized messages")
    ap.add_argument("--messages", default="data/normalized_messages.jsonl")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()

    root = Path(args.out)
    messages = load_messages(Path(args.messages))
    ensure_dir(root / "reports")
    ensure_dir(root / "wiki")

    write(root / "reports" / "initial-project-brief.md", make_initial_brief(messages))
    write(root / "reports" / "open-actions-first-pass.md", make_open_actions(messages))
    make_group_pages(messages, root)
    make_topic_pages(messages, root)
    make_action_item_pages(messages, root)
    make_risk_pages(messages, root)
    make_decision_pages(messages, root)
    make_obsidian_bases(root)
    make_control_room(root)
    make_index(messages, root)
    make_timeline(messages, root)
    make_log(messages, root)

    print(f"Generated first-pass reports/wiki from {len(messages):,} messages")


if __name__ == "__main__":
    main()
