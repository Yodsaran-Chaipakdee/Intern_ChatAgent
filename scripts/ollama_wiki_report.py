#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from common import (
    classify_topics,
    ensure_dir,
    is_action_like,
    is_decision_like,
    is_risk_like,
    redact,
    short_snippet,
)
from parse_line_exports import parse_file


BANGKOK = timezone(timedelta(hours=7))

REPORTS = {
    "gno_report.md": {
        "title": "รายงานสรุปเฉพาะเรื่อง กนอ.",
        "focus": "วิเคราะห์เฉพาะประเด็นที่เกี่ยวข้องกับ กนอ. / IEAT / นิคมอุตสาหกรรม / ผู้บริหาร / คณะกรรมการ / การตรวจรับ / การประสานงานกับหน่วยงานเจ้าของโครงการ",
        "must_include": [
            "บทสรุปผู้บริหารเฉพาะบริบท กนอ.",
            "ประเด็นหลักที่ กนอ. ต้องรับทราบหรือตัดสินใจ",
            "สถานะงานที่เกี่ยวข้องกับ กนอ. แยกตามสายงาน",
            "งานค้างและ follow-up ที่ต้องประสาน กนอ.",
            "ความเสี่ยงและตัวติดขัดที่กระทบ กนอ.",
            "decision / ข้อตกลง / สัญญาณการอนุมัติที่เกี่ยวข้อง",
            "ข้อเสนอแผนดำเนินการ 7 วัน / 30 วัน",
        ],
    },
    "overview_report.md": {
        "title": "รายงานภาพรวมโครงการ",
        "must_include": [
            "บทสรุปผู้บริหารแบบอ่านเร็ว",
            "สถานะรวมของโครงการและระดับความเสี่ยง",
            "โครงการ/สายงานหลักที่กำลังเดินอยู่",
            "ประเด็นเร่งด่วนที่ต้องตัดสินใจหรือติดตาม",
            "แผนปฏิบัติการ 7 วัน / 30 วัน",
            "ลิงก์ความสัมพันธ์ระหว่างรายงานย่อยทั้งชุด",
        ],
    },
    "executive_summary.md": {
        "title": "สรุปผู้บริหาร",
        "must_include": [
            "สถานะรวมของโครงการ",
            "โครงการ/สายงานหลักที่กำลังเดินอยู่",
            "อัปเดตสำคัญ",
            "ประเด็นกังวลระดับสูง",
            "ภาพรวมเชิงกลยุทธ์",
        ],
    },
    "pending_tasks.md": {
        "title": "งานค้างและรายการติดตาม",
        "must_include": [
            "งานเปิดที่ยังต้องติดตาม",
            "ผู้รับผิดชอบที่อนุมานได้",
            "ระดับความสำคัญ",
            "ข้อเสนอการดำเนินการถัดไป",
            "ช่องว่างของการ follow-up",
        ],
    },
    "project_timeline.md": {
        "title": "ลำดับเหตุการณ์โครงการ",
        "must_include": [
            "เหตุการณ์ตามลำดับเวลา",
            "การเปลี่ยนแปลงกำหนดการ",
            "หมุดหมายสำคัญ",
            "การอ้างอิง deadline หรือกรอบเวลา",
        ],
    },
    "decision_log.md": {
        "title": "บันทึกการตัดสินใจ",
        "must_include": [
            "การตัดสินใจสำคัญ",
            "บริบทก่อนเกิดการตัดสินใจ",
            "ผลกระทบต่อโครงการ",
        ],
    },
    "issues_and_blockers.md": {
        "title": "ปัญหา ความเสี่ยง และตัวติดขัด",
        "must_include": [
            "ตัวติดขัดที่ยัง active",
            "ความเสี่ยง",
            "ปัญหาด้าน dependency",
            "ข้อเสนอการ escalate",
        ],
    },
    "cross_group_analysis.md": {
        "title": "การวิเคราะห์ข้ามกลุ่มสนทนา",
        "must_include": [
            "หัวข้อที่ซ้อนทับกันระหว่างกลุ่ม",
            "dependency ของข้อมูล",
            "การเชื่อมโยงบริบท",
            "ช่องว่างการประสานงาน",
        ],
    },
    "knowledge_map.md": {
        "title": "แผนที่ความรู้โครงการ",
        "must_include": [
            "โครงการ",
            "ส่วนประกอบของระบบ",
            "ทีมและผู้มีส่วนเกี่ยวข้อง",
            "dependency",
            "ความสัมพันธ์ของงาน",
            "บริบทการปฏิบัติงาน",
        ],
    },
}

TOPIC_LABELS = {
    "cctv-camera-network": "CCTV / กล้อง / Network / Firewall",
    "iot-pm-cm-sla": "IoT / PM-CM / SLA / อุปกรณ์ภาคสนาม",
    "bim-3d-model": "BIM / 3D Model / iTwin / Point Cloud",
    "dashboard-web-api": "Dashboard / Web / API / Production",
    "vr-command-center": "VR Command Center / Prototype",
    "stakeholder-coordination": "Stakeholder / กนอ. / ประชุม / ผู้บริหาร",
    "commercial-contract-admin": "Commercial / Contract / เอกสาร / ตรวจรับ",
}

EXTRA_TOPIC_KEYWORDS = {
    "field-incident": ["offline", "ไม่ขึ้น", "เสีย", "ล่ม", "bug", "ปัญหา", "ติด", "ไม่ทัน"],
    "schedule-meeting": ["ประชุม", "นัด", "เวลา", "พรุ่งนี้", "วันจันทร์", "วันศุกร์", "deadline", "ภายใน"],
    "handover-acceptance": ["ส่งมอบ", "ตรวจรับ", "งวด", "เอกสาร", "เซ็น", "อนุมัติ"],
    "data-api": ["api", "spec", "database", "data", "format", "device id", "dashboard"],
}

SCHEDULE_RE = re.compile(
    r"(ประชุม|นัด|เวลา|พรุ่งนี้|วันนี้|วันจันทร์|วันอังคาร|วันพุธ|วันพฤหัส|วันศุกร์|วันเสาร์|วันอาทิตย์|deadline|ภายใน|\d{1,2}[.:]\d{2}|\d{1,2}/\d{1,2}/\d{2,4})",
    re.I,
)
PROGRESS_RE = re.compile(r"(เสร็จ|เรียบร้อย|อัพเดท|update|ส่งแล้ว|แก้แล้ว|deploy|ทดสอบ|ตรวจสอบแล้ว|ดำเนินการ)", re.I)
OWNER_RE = re.compile(r"@([^\s@,;:]+(?:\s+[^\s@,;:]+)?)")
EMOJI_RE = re.compile(
    "["
    "\U0001F1E6-\U0001F1FF"
    "\U0001F300-\U0001FAFF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "]+"
)


def evidence_id(msg: Dict) -> str:
    return f"[{msg.get('message_id', '')}]"


def safe_text(text: str, limit: int = 280) -> str:
    return short_snippet(redact(text, redact_urls=True), limit).replace("|", "\\|")


def topic_names(msg: Dict) -> List[str]:
    tags = list(msg.get("tags") or [])
    text = msg.get("text", "").lower()
    for topic, words in EXTRA_TOPIC_KEYWORDS.items():
        if any(word.lower() in text for word in words):
            tags.append(topic)
    return sorted(set(tags)) or ["uncategorized"]


def primary_topic(msg: Dict) -> str:
    return topic_names(msg)[0]


def topic_label(topic: str) -> str:
    return TOPIC_LABELS.get(topic, topic)


def score_message(msg: Dict, kind: str) -> tuple:
    text = msg.get("text", "")
    tags = topic_names(msg)
    recency = msg.get("timestamp", "")
    length = min(len(text), 800)
    kind_bonus = 0
    if kind == "actions" and is_action_like(text):
        kind_bonus += 8
    if kind == "risks" and is_risk_like(text):
        kind_bonus += 8
    if kind == "decisions" and is_decision_like(text):
        kind_bonus += 8
    if kind == "schedule" and SCHEDULE_RE.search(text):
        kind_bonus += 8
    if kind == "progress" and PROGRESS_RE.search(text):
        kind_bonus += 8
    if "uncategorized" not in tags:
        kind_bonus += len(tags)
    return (kind_bonus, recency, length)


def top_messages(messages: Sequence[Dict], kind: str, limit: int) -> List[Dict]:
    predicates = {
        "actions": lambda t: is_action_like(t) or "@" in t,
        "risks": is_risk_like,
        "decisions": is_decision_like,
        "schedule": lambda t: bool(SCHEDULE_RE.search(t)),
        "progress": lambda t: bool(PROGRESS_RE.search(t)),
    }
    pred = predicates[kind]
    found = [m for m in messages if m.get("message_type") == "text" and pred(m.get("text", ""))]
    found.sort(key=lambda m: score_message(m, kind), reverse=True)
    return found[:limit]


def latest_messages(messages: Sequence[Dict], limit: int) -> List[Dict]:
    found = [m for m in messages if m.get("message_type") == "text" and len(m.get("text", "")) >= 16]
    found.sort(key=lambda m: m.get("timestamp", ""), reverse=True)
    return found[:limit]


def load_messages(input_dir: Path) -> List[Dict]:
    files = sorted(p for p in input_dir.glob("*.txt") if p.is_file())
    messages: List[Dict] = []
    for path in files:
        messages.extend(parse_file(path))
    messages.sort(key=lambda m: m.get("timestamp", ""))
    return messages


def write_normalized(messages: Sequence[Dict], output_path: Path) -> None:
    ensure_dir(output_path.parent)
    with output_path.open("w", encoding="utf-8") as f:
        for msg in messages:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")


def group_summary(messages: Sequence[Dict]) -> str:
    groups = Counter(m.get("source_id", "") for m in messages)
    topics_by_group: Dict[str, Counter] = defaultdict(Counter)
    date_by_group: Dict[str, List[str]] = defaultdict(list)
    for msg in messages:
        group = msg.get("source_id", "")
        date = msg.get("date")
        if date:
            date_by_group[group].append(date)
        for topic in topic_names(msg):
            topics_by_group[group][topic] += 1

    lines = ["## Source Groups", "", "| Group | Messages | Date range | Main topics |", "| --- | ---: | --- | --- |"]
    for group, count in groups.most_common():
        dates = sorted(date_by_group[group])
        date_range = f"{dates[0]} to {dates[-1]}" if dates else "unknown"
        topics = ", ".join(f"{topic_label(t)} ({c})" for t, c in topics_by_group[group].most_common(5))
        lines.append(f"| `{group}` | {count:,} | {date_range} | {topics or 'uncategorized'} |")
    return "\n".join(lines)


def topic_summary(messages: Sequence[Dict]) -> str:
    topics = Counter(t for msg in messages for t in topic_names(msg))
    by_topic_group: Dict[str, Counter] = defaultdict(Counter)
    latest_by_topic: Dict[str, str] = {}
    for msg in messages:
        for topic in topic_names(msg):
            by_topic_group[topic][msg.get("source_id", "")] += 1
            latest_by_topic[topic] = max(latest_by_topic.get(topic, ""), msg.get("date", ""))

    lines = ["## Topic Inventory", "", "| Topic | Hits | Main groups | Latest date |", "| --- | ---: | --- | --- |"]
    for topic, count in topics.most_common(15):
        groups = ", ".join(g for g, _ in by_topic_group[topic].most_common(4))
        lines.append(f"| {topic_label(topic)} | {count:,} | {groups} | {latest_by_topic.get(topic, '')} |")
    return "\n".join(lines)


def evidence_table(title: str, rows: Sequence[Dict], limit: int = 45) -> str:
    lines = [f"## {title}", "", "| Date | Group | Sender | Topic | Evidence | Text |", "| --- | --- | --- | --- | --- | --- |"]
    for msg in rows[:limit]:
        lines.append(
            f"| {msg.get('date','')} | `{msg.get('source_id','')}` | {safe_text(msg.get('sender_name',''), 40)} | "
            f"{topic_label(primary_topic(msg))} | {evidence_id(msg)} | {safe_text(msg.get('text',''))} |"
        )
    return "\n".join(lines)


def cross_group_summary(messages: Sequence[Dict]) -> str:
    topic_groups: Dict[str, Counter] = defaultdict(Counter)
    for msg in messages:
        for topic in topic_names(msg):
            topic_groups[topic][msg.get("source_id", "")] += 1

    lines = ["## Cross-Group Topic Overlap", "", "| Topic | Groups where discussed | Coordination risk |", "| --- | --- | --- |"]
    for topic, groups in sorted(topic_groups.items(), key=lambda item: len(item[1]), reverse=True):
        if len(groups) < 2:
            continue
        group_text = ", ".join(f"`{g}` ({c})" for g, c in groups.most_common())
        risk = "High" if len(groups) >= 4 else "Medium"
        lines.append(f"| {topic_label(topic)} | {group_text} | {risk} |")
    return "\n".join(lines)


def build_evidence_pack(messages: Sequence[Dict], report_name: str) -> str:
    dates = sorted({m.get("date", "") for m in messages if m.get("date")})
    header = [
        "# Evidence Pack For Ollama",
        "",
        f"- Report target: `{report_name}`",
        f"- Parsed messages: {len(messages):,}",
        f"- Date range: {dates[0] if dates else 'unknown'} to {dates[-1] if dates else 'unknown'}",
        f"- Source groups: {len({m.get('source_id') for m in messages})}",
        "",
        group_summary(messages),
        "",
        topic_summary(messages),
        "",
        cross_group_summary(messages),
        "",
    ]

    sections = {
        "overview_report.md": [
            evidence_table("Recent High-Signal Updates", latest_messages(messages, 35), 35),
            evidence_table("Task And Follow-Up Candidates", top_messages(messages, "actions", 35), 35),
            evidence_table("Risks And Critical Concerns", top_messages(messages, "risks", 35), 35),
            evidence_table("Decision Candidates", top_messages(messages, "decisions", 25), 25),
        ],
        "executive_summary.md": [
            evidence_table("Recent High-Signal Updates", latest_messages(messages, 35), 35),
            evidence_table("Risks And Critical Concerns", top_messages(messages, "risks", 30), 30),
            evidence_table("Progress Signals", top_messages(messages, "progress", 25), 25),
        ],
        "pending_tasks.md": [
            evidence_table("Task And Follow-Up Candidates", top_messages(messages, "actions", 70), 70),
            evidence_table("Missing Follow-Up Risk Signals", top_messages(messages, "risks", 35), 35),
            evidence_table("Recent Requests", latest_messages(messages, 25), 25),
        ],
        "project_timeline.md": [
            evidence_table("Schedule And Deadline Signals", top_messages(messages, "schedule", 75), 75),
            evidence_table("Progress And Milestone Signals", top_messages(messages, "progress", 55), 55),
        ],
        "decision_log.md": [
            evidence_table("Decision Candidates", top_messages(messages, "decisions", 70), 70),
            evidence_table("Context Around Recent Decisions", latest_messages(messages, 30), 30),
        ],
        "issues_and_blockers.md": [
            evidence_table("Issue And Blocker Candidates", top_messages(messages, "risks", 80), 80),
            evidence_table("Dependency / Task Signals", top_messages(messages, "actions", 35), 35),
        ],
        "cross_group_analysis.md": [
            evidence_table("Cross-Group Evidence Samples", latest_messages(messages, 45), 45),
            evidence_table("Repeated Task Signals", top_messages(messages, "actions", 45), 45),
            evidence_table("Repeated Risk Signals", top_messages(messages, "risks", 35), 35),
        ],
        "knowledge_map.md": [
            evidence_table("Project Components And Context Signals", latest_messages(messages, 45), 45),
            evidence_table("Action/Dependency Signals", top_messages(messages, "actions", 45), 45),
            evidence_table("Decision Signals", top_messages(messages, "decisions", 35), 35),
        ],
    }
    return "\n".join(header + sections[report_name])


def read_text_clip(path: Path, limit: int = 9000, tail: bool = False) -> str:
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) <= limit:
        return text
    if tail:
        return "[clipped: showing latest section]\n" + text[-limit:]
    return text[:limit] + "\n[clipped]"


def markdown_block(path: Path, root: Path, limit: int = 9000, tail: bool = False) -> str:
    text = read_text_clip(path, limit=limit, tail=tail)
    if not text:
        return ""
    rel = path.relative_to(root).as_posix()
    return f"\n\n## Source: `{rel}`\n\n{text}"


def focused_markdown_snippets(root: Path, keywords: Sequence[str], limit: int = 180) -> str:
    wiki = root / "wiki"
    snippets: List[str] = ["\n\n# Focused Evidence Snippets"]
    count = 0
    for path in sorted(wiki.rglob("*.md")):
        if count >= limit:
            break
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        rel = path.relative_to(root).as_posix()
        current_heading = ""
        emitted_for_file = 0
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#"):
                current_heading = stripped
                continue
            if not stripped or len(stripped) < 12:
                continue
            if any(keyword.lower() in stripped.lower() for keyword in keywords):
                if emitted_for_file == 0:
                    snippets.append(f"\n## Source: `{rel}`")
                if current_heading:
                    snippets.append(f"- Context: {current_heading}")
                snippets.append(f"- {stripped[:900]}")
                count += 1
                emitted_for_file += 1
                if count >= limit or emitted_for_file >= 8:
                    break
    return "\n".join(snippets)


def newest_files(folder: Path, pattern: str = "*.md", limit: int = 30) -> List[Path]:
    if not folder.exists():
        return []
    files = [p for p in folder.glob(pattern) if p.is_file()]
    files.sort(key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    return files[:limit]


def build_wiki_evidence_pack(root: Path, report_name: str) -> str:
    wiki = root / "wiki"
    reports = root / "reports"
    if report_name == "gno_report.md":
        gno_focus_files = [
            wiki / "index.md",
            wiki / "control-room.md",
            wiki / "topics" / "stakeholder-coordination.md",
            wiki / "topics" / "commercial-contract-admin.md",
            wiki / "topics" / "dashboard-web-api.md",
            wiki / "topics" / "iot-pm-cm-sla.md",
            wiki / "topics" / "cctv-camera-network.md",
            wiki / "groups" / "กนอ-ดิทโต้-iot.md",
            wiki / "groups" / "กนอ-เชื่อมกล้องบางพลี.md",
            wiki / "groups" / "กนอ-vr-team.md",
            wiki / "groups" / "dtx-px-กนอ.md",
            reports / "open-actions-first-pass.md",
        ]
        parts = [
            "# Evidence Pack From Project Wiki",
            "",
            f"- Report target: `{report_name}`",
            "- Source mode: `wiki`",
            "- Focus: กนอ. / IEAT / นิคมอุตสาหกรรม / ผู้บริหาร / คณะกรรมการ / ตรวจรับ / stakeholder coordination",
        ]
        for path in gno_focus_files:
            block = markdown_block(path, root, limit=14000, tail=path.name == "timeline.md")
            if block:
                parts.append(block)
        parts.append(
            focused_markdown_snippets(
                root,
                keywords=[
                    "กนอ",
                    "นิคม",
                    "ผู้บริหาร",
                    "คณะกรรมการ",
                    "ตรวจรับ",
                    "ส่งมอบ",
                    "งวด",
                    "อนุมัติ",
                    "ประชุม",
                    "บางพลี",
                    "สมุทรสาคร",
                    "ลาดกระบัง",
                    "API",
                    "Dashboard",
                    "BIM",
                    "CCTV",
                    "IoT",
                ],
                limit=220,
            )
        )
        return "\n".join(part for part in parts if part)

    parts = [
        "# Evidence Pack From Project Wiki",
        "",
        f"- Report target: `{report_name}`",
        "- Source mode: `wiki`",
        "- Wiki is treated as the project memory/cache generated from LINE exports.",
    ]

    for path in [
        wiki / "index.md",
        wiki / "control-room.md",
        reports / "initial-project-brief.md",
        reports / "open-actions-first-pass.md",
    ]:
        block = markdown_block(path, root, limit=9000)
        if block:
            parts.append(block)

    # Timeline can be very large; latest entries are usually most relevant for current reports.
    block = markdown_block(wiki / "timeline.md", root, limit=14000, tail=True)
    if block:
        parts.append(block)

    for folder, limit, clip in [
        (wiki / "topics", 20, 6500),
        (wiki / "groups", 20, 5500),
    ]:
        for path in newest_files(folder, limit=limit):
            parts.append(markdown_block(path, root, limit=clip))

    report_specific_dirs = {
        "gno_report.md": ["action-items", "risks", "decisions"],
        "overview_report.md": ["action-items", "risks", "decisions"],
        "executive_summary.md": ["action-items", "risks", "decisions"],
        "pending_tasks.md": ["action-items"],
        "project_timeline.md": ["action-items", "risks", "decisions"],
        "decision_log.md": ["decisions"],
        "issues_and_blockers.md": ["risks", "action-items"],
        "cross_group_analysis.md": ["action-items", "risks", "decisions"],
        "knowledge_map.md": ["action-items", "risks", "decisions"],
    }
    for subdir in report_specific_dirs.get(report_name, []):
        for path in newest_files(wiki / subdir, limit=35):
            parts.append(markdown_block(path, root, limit=2600))

    return "\n".join(part for part in parts if part)


def refresh_wiki(root: Path, input_dir: Path, data_path: Path) -> None:
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    data_dir = data_path.parent
    commands = [
        [sys.executable, "scripts/parse_line_exports.py", "--input", str(input_dir), "--output", str(data_dir)],
        [sys.executable, "scripts/generate_first_pass.py", "--messages", str(data_path), "--out", "."],
    ]
    for cmd in commands:
        subprocess.run(cmd, cwd=root, env=env, check=True)


def build_prompt(report_name: str, report_spec: Dict, evidence_pack: str) -> str:
    must_include = "\n".join(f"- {item}" for item in report_spec["must_include"])
    focus = report_spec.get("focus", "วิเคราะห์ภาพรวมตามชื่อรายงาน")
    return f"""คุณคือผู้เชี่ยวชาญวิเคราะห์โครงการภาษาไทยและเป็น AI project secretary ระดับผู้บริหาร

ให้วิเคราะห์หลักฐานจาก LINE export ใน evidence pack ด้านล่าง แล้วเขียนรายงาน markdown แบบมืออาชีพ 1 ฉบับ

ข้อบังคับด้านภาษา:
- เขียนรายงานเป็นภาษาไทยเป็นหลักทั้งหมด
- หัวข้อ ตาราง bullet และคำอธิบายต้องเป็นภาษาไทย
- ใช้คำอังกฤษได้เฉพาะชื่อระบบ ชื่อเทคนิค ชื่อไฟล์ ชื่อทีม หรือคำที่ใช้จริงในหลักฐาน เช่น API, Dashboard, BIM, IoT, CCTV, Digital Twin
- ห้ามเขียนหัวข้ออังกฤษ เช่น Executive Summary, Key Insight, Actionable Insights, Dependencies ถ้าไม่จำเป็น ให้แปลเป็นไทย
- ห้ามใช้ emoji หรือสัญลักษณ์ตกแต่งพิเศษ เพราะต้องใช้ในเอกสารราชการ/ผู้บริหาร
- ถ้าข้อมูลไม่ชัด ให้เขียนว่า "ยังไม่ชัดเจน" หรือ "ต้องตรวจสอบยืนยัน" อย่าเดาเกินหลักฐาน

วัตถุประสงค์:
แปลงบทสนทนา LINE ภาษาไทยที่กระจัดกระจายให้เป็น project intelligence สำหรับระบบเลขาโครงการ AI ที่ผู้บริหารอ่านแล้วนำไปตัดสินใจได้

ไฟล์รายงานเป้าหมาย: {report_name}
ชื่อรายงาน: {report_spec["title"]}
ขอบเขตรายงาน: {focus}

รายงานนี้ต้องมี:
{must_include}

ข้อกำหนดการวิเคราะห์:
- ใช้ความเข้าใจภาษาไทยและบริบทการทำงานไทยเป็นหลัก
- เชื่อมโยงประเด็นที่กระจายอยู่หลายกลุ่มแชต
- รวมบริบทที่ซ้ำหรือเหลื่อมกันให้เป็นภาพโครงการเดียว
- ตรวจจับความไม่สอดคล้อง งานที่ตกหล่น ownership ที่หาย หัวข้อที่ค้างซ้ำ และ bottleneck เชิงปฏิบัติการ
- อนุมาน owner ได้เมื่อมีหลักฐาน เช่น @mention ผู้ส่ง หรือบริบทงาน แต่ต้องระบุระดับความมั่นใจ
- ให้ความสำคัญกับ insight ที่นำไปปฏิบัติได้ มากกว่า summary ทั่วไป
- ใช้ markdown ที่เป็นระเบียบ มีตารางเมื่อช่วยให้อ่านง่าย
- อ้าง evidence ID เช่น [group:000123] ในแถวตารางหรือ bullet ที่เกี่ยวข้อง
- อย่าสร้างข้อเท็จจริงที่ไม่มีหลักฐานรองรับ
- ถ้าไฟล์รายงานเป็นรายงานเฉพาะเรื่อง ให้ตัดประเด็นที่ไม่เกี่ยวกับขอบเขตรายงานออก แม้จะอยู่ใน evidence pack
- ถ้าเป็น `gno_report.md` ต้องขึ้นต้นด้วย `# รายงานสรุปเฉพาะเรื่อง กนอ.` และต้องไม่ตอบเป็น template ว่าไม่มี Action Item หาก evidence pack มีหลักฐานเกี่ยวกับงาน/ความเสี่ยง/การประสานงาน
- ห้ามใส่ตัวอย่างสมมุติ เช่น คุณ A, คุณ B, เอกสาร A ให้ใช้เฉพาะสิ่งที่มี evidence ID เท่านั้น
- ตอบเฉพาะเนื้อหารายงาน markdown ไม่ต้องครอบด้วย code fence

Evidence pack:
{evidence_pack}
"""


def call_ollama(host: str, model: str, prompt: str, timeout: int, num_ctx: int) -> str:
    url = host.rstrip("/") + "/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.15,
            "top_p": 0.9,
            "num_ctx": num_ctx,
        },
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Ollama at {url}: {exc}") from exc
    response = body.get("response", "").strip()
    if not response:
        raise RuntimeError(f"Ollama returned an empty response for model {model}")
    return response


def report_footer(model: str, evidence_count: int | None, source_label: str) -> str:
    now = datetime.now(BANGKOK).isoformat(timespec="seconds")
    count_text = f" {evidence_count:,} รายการ" if evidence_count is not None else ""
    return (
        "\n\n---\n"
        f"สร้างด้วย Ollama local model `{model}` เวลา {now} Bangkok time. "
        f"แหล่งหลักฐาน: {source_label}{count_text}."
    )


def write_report(path: Path, content: str, model: str, evidence_count: int | None, source_label: str) -> None:
    ensure_dir(path.parent)
    cleaned = EMOJI_RE.sub("", content).strip()
    if not cleaned.startswith("#"):
        cleaned = f"# {path.stem.replace('_', ' ').title()}\n\n{cleaned}"
    path.write_text(cleaned + report_footer(model, evidence_count, source_label) + "\n", encoding="utf-8")


def selected_reports(all_reports: Dict[str, Dict], only: Iterable[str] | None) -> Dict[str, Dict]:
    if not only:
        return all_reports
    normalized = {name if name.endswith(".md") else f"{name}.md" for name in only}
    missing = normalized - set(all_reports)
    if missing:
        raise SystemExit(f"Unknown report(s): {', '.join(sorted(missing))}")
    return {name: all_reports[name] for name in all_reports if name in normalized}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate executive markdown reports using local Ollama.")
    parser.add_argument("--source", choices=["wiki", "raw"], default="wiki", help="Evidence source. Default reads the generated wiki cache.")
    parser.add_argument("--refresh-wiki", action="store_true", help="Re-parse LINE exports and regenerate wiki before Ollama reports.")
    parser.add_argument("--input", default="raw/line-exports", help="Folder containing LINE .txt exports")
    parser.add_argument("--wiki", default="wiki", help="Generated project wiki folder")
    parser.add_argument("--reports", default="reports", help="Output reports folder")
    parser.add_argument("--data", default="data/normalized_messages.jsonl", help="Normalized message JSONL output")
    parser.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", "gemma4:latest"))
    parser.add_argument("--host", default=os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--num-ctx", type=int, default=32768)
    parser.add_argument("--only", nargs="*", help="Generate only selected report filenames")
    args = parser.parse_args()

    root = Path(".").resolve()
    input_dir = Path(args.input)
    data_path = Path(args.data)
    wiki_dir = Path(args.wiki)

    if args.refresh_wiki:
        if not input_dir.exists():
            raise SystemExit(f"LINE export folder not found: {input_dir}")
        print("Refreshing wiki from LINE exports ...", flush=True)
        refresh_wiki(root, input_dir, data_path)

    reports = selected_reports(REPORTS, args.only)
    out_dir = ensure_dir(args.reports)
    messages: List[Dict] = []
    source_label = f"project wiki cache จาก `{wiki_dir.as_posix()}/`"
    evidence_count: int | None = None

    if args.source == "raw":
        if not input_dir.exists():
            raise SystemExit(f"LINE export folder not found: {input_dir}")
        messages = load_messages(input_dir)
        if not messages:
            raise SystemExit(f"No LINE messages parsed from: {input_dir}")
        for msg in messages:
            msg["tags"] = classify_topics(msg.get("text", ""))
        write_normalized(messages, data_path)
        evidence_count = len(messages)
        source_label = f"ข้อความ LINE ที่ parse แล้วจาก `{input_dir.as_posix()}/`"
        print(f"Parsed {len(messages):,} messages from {input_dir}")
    else:
        if not wiki_dir.exists():
            raise SystemExit(f"Wiki folder not found: {wiki_dir}. Run with --refresh-wiki first.")
        wiki_file_count = len([p for p in wiki_dir.rglob("*.md") if p.is_file()])
        evidence_count = wiki_file_count
        print(f"Using wiki evidence from {wiki_dir} ({wiki_file_count:,} markdown files)")

    print(f"Using Ollama model: {args.model}")

    for filename, spec in reports.items():
        print(f"Generating {filename} ...", flush=True)
        if args.source == "raw":
            evidence_pack = build_evidence_pack(messages, filename)
        else:
            evidence_pack = build_wiki_evidence_pack(root, filename)
        prompt = build_prompt(filename, spec, evidence_pack)
        content = call_ollama(args.host, args.model, prompt, args.timeout, args.num_ctx)
        write_report(out_dir / filename, content, args.model, evidence_count, source_label)
        print(f"Wrote {out_dir / filename}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
