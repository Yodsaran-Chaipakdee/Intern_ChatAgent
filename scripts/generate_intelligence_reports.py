#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Sequence, Tuple

from common import ensure_dir, is_action_like, is_decision_like, is_risk_like, redact, short_snippet


TOPIC_LABELS = {
    "stakeholder-coordination": "ประสานงานผู้มีส่วนเกี่ยวข้อง / กนอ. / คณะกรรมการ",
    "iot-pm-cm-sla": "IoT / PM-CM / SLA / อุปกรณ์ภาคสนาม",
    "dashboard-web-api": "Dashboard / Web / API / Production",
    "bim-3d-model": "BIM / 3D Model / iTwin / Point Cloud",
    "commercial-contract-admin": "สัญญา / งวดงาน / ตรวจรับ / เอกสาร",
    "cctv-camera-network": "CCTV / กล้อง / Network / Firewall",
    "vr-command-center": "VR / Command Center / Prototype",
}

THEMES: Dict[str, Dict[str, Sequence[str]]] = {
    "dashboard-web-api": {
        "label": "Dashboard / Website / API",
        "keywords": ["dashboard", "website", "หน้าเว็บ", "web", "api", "production", "deploy", "bigdata", "grafana"],
    },
    "iot-offline-pmcm": {
        "label": "IoT Offline / PM-CM / SLA",
        "keywords": ["iot", "offline", "ออฟไลน์", "pm", "cm", "sla", "sensor", "device", "อุปกรณ์"],
    },
    "cctv-network": {
        "label": "CCTV / กล้อง / Network",
        "keywords": ["cctv", "กล้อง", "camera", "rtsp", "firewall", "cert", "domain", "onvif"],
    },
    "bim-delivery": {
        "label": "BIM / 13 นิคม / Model Delivery",
        "keywords": ["bim", "revit", "point cloud", "pointcloud", "itwin", "model", "โมเดล", "13 นิคม"],
    },
    "water-pump-level": {
        "label": "ระดับน้ำ / ปั๊มน้ำ / น้ำเสีย",
        "keywords": ["ระดับน้ำ", "ปั๊ม", "pump", "น้ำเสีย", "น้ำท่วม", "water level"],
    },
    "air-quality": {
        "label": "คุณภาพอากาศ / ค่าเป็นศูนย์ / Sensor",
        "keywords": ["คุณภาพอากาศ", "co", "no2", "so2", "pm2.5", "pm10", "ค่าเท่ากับ 0"],
    },
    "stakeholder-meetings": {
        "label": "ประชุม / คณะกรรมการ / ผู้บริหาร / หน่วยงาน",
        "keywords": ["ประชุม", "กรรมการ", "ผู้บริหาร", "กนอ", "นัด", "meeting", "อบรม"],
    },
    "contract-acceptance": {
        "label": "งวดงาน / ส่งมอบ / ตรวจรับ / เอกสาร",
        "keywords": ["งวด", "ส่งมอบ", "ตรวจรับ", "สัญญา", "invoice", "payment", "ใบเสนอราคา", "po"],
    },
    "vr-command-center": {
        "label": "VR Command Center",
        "keywords": ["vr", "virtual", "command center", "exe", "apk", "prototype", "poc"],
    },
}

DEADLINE_KEYWORDS = [
    "วันนี้", "พรุ่งนี้", "ภายใน", "ก่อน", "นัด", "ประชุม", "อบรม", "deadline", "กำหนด",
    "จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์", "เสาร์", "อาทิตย์", "มกราคม", "กุมภาพันธ์",
    "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม",
    "พฤศจิกายน", "ธันวาคม", "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
    "oct", "nov", "dec",
]

PROGRESS_KEYWORDS = [
    "update", "อัพเดท", "ดำเนินการ", "เรียบร้อย", "deploy", "แก้ไขแล้ว", "ส่งแล้ว",
    "ตรวจสอบแล้ว", "ติดตั้ง", "เข้าดำเนินการ", "ทดสอบ",
]

DEPENDENCY_KEYWORDS = [
    "รอ", "ขอข้อมูล", "ต้องการข้อมูล", "ขึ้นกับ", "depends", "dependency", "ประสาน", "ส่งต่อ",
    "จากทีม", "จากทาง", "ให้ทาง", "ข้อมูลจาก",
]

DONE_HINTS = ["เรียบร้อย", "เสร็จ", "ปิดงาน", "แก้ไขแล้ว", "done", "complete", "completed", "resolved"]


def load_messages(path: Path) -> List[Dict]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write(path: Path, content: str) -> None:
    ensure_dir(path.parent)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def evidence(msg: Dict) -> str:
    return f"[{msg.get('message_id', '')}]"


def snip(msg: Dict, limit: int = 150) -> str:
    return short_snippet(msg.get("text", ""), limit)


def topic_label(topic: str) -> str:
    return TOPIC_LABELS.get(topic, topic or "ไม่จัดหมวด")


def text_of(msg: Dict) -> str:
    return msg.get("text", "")


def lower_text(msg: Dict) -> str:
    return text_of(msg).lower()


def contains_any(msg: Dict, keywords: Sequence[str]) -> bool:
    t = lower_text(msg)
    return any(k.lower() in t for k in keywords)


def date_key(msg: Dict) -> Tuple[str, str, str]:
    return (msg.get("date", ""), msg.get("time", ""), msg.get("message_id", ""))


def is_text(msg: Dict) -> bool:
    return msg.get("message_type") == "text" and bool(msg.get("text", "").strip())


def candidate_messages(messages: List[Dict], predicate: Callable[[Dict], bool], limit: int = 80) -> List[Dict]:
    found = [m for m in messages if is_text(m) and predicate(m)]
    found.sort(key=lambda m: (m.get("date", ""), len(m.get("tags", [])), len(m.get("text", ""))), reverse=True)
    return found[:limit]


def first_topic(msg: Dict) -> str:
    tags = msg.get("tags") or []
    return tags[0] if tags else "uncategorized"


def theme_hits(messages: List[Dict]) -> Dict[str, List[Dict]]:
    out: Dict[str, List[Dict]] = defaultdict(list)
    for msg in messages:
        if not is_text(msg):
            continue
        for key, meta in THEMES.items():
            if contains_any(msg, meta["keywords"]):
                out[key].append(msg)
    return out


def priority_for(msg: Dict, recent_cutoff: str) -> str:
    text = lower_text(msg)
    high_words = ["ไม่ทัน", "offline", "ออฟไลน์", "เสีย", "ไม่ขึ้น", "ไม่สามารถ", "ประชุม", "อบรม", "ส่งมอบ", "ตรวจรับ"]
    if msg.get("date", "") >= recent_cutoff and any(w in text for w in high_words):
        return "สูง"
    if any(t in msg.get("tags", []) for t in ["iot-pm-cm-sla", "cctv-camera-network", "dashboard-web-api"]):
        return "สูง"
    if contains_any(msg, DEADLINE_KEYWORDS):
        return "กลาง-สูง"
    return "กลาง"


def infer_owner(msg: Dict) -> Tuple[str, str]:
    text = text_of(msg)
    mentions = re.findall(r"@([^\s@]{2,40})", text)
    if mentions:
        return mentions[0], "กล่าวถึงด้วย @mention"
    sender = redact(msg.get("sender_name", "") or "ไม่ทราบ")
    if sender and sender.lower() not in {"system", "unknown"}:
        return sender, "อนุมานจากผู้ส่งข้อความ"
    return "ยังไม่ชัดเจน", "ต้องยืนยัน owner"


def status_hint(msg: Dict) -> str:
    t = lower_text(msg)
    if any(k in t for k in DONE_HINTS):
        return "อาจเสร็จ/ต้องยืนยัน"
    if is_risk_like(text_of(msg)):
        return "ติดขัด/เสี่ยง"
    if contains_any(msg, DEADLINE_KEYWORDS):
        return "มีกรอบเวลา"
    return "เปิดอยู่/ต้องติดตาม"


def source_counts(messages: Iterable[Dict]) -> Counter:
    return Counter(m.get("source_id", "") for m in messages)


def topic_counts(messages: Iterable[Dict]) -> Counter:
    c = Counter()
    for m in messages:
        c.update(m.get("tags", []))
    return c


def theme_counts_by_source(messages: List[Dict]) -> Dict[str, Counter]:
    counts = {key: Counter() for key in THEMES}
    for key, hits in theme_hits(messages).items():
        counts[key].update(m.get("source_id", "") for m in hits)
    return counts


def markdown_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        safe = [str(cell).replace("\n", " ").replace("|", "\\|") for cell in row]
        lines.append("| " + " | ".join(safe) + " |")
    return "\n".join(lines)


def summarize_status(messages: List[Dict], themes: Dict[str, List[Dict]]) -> str:
    recent = [m for m in messages if m.get("date", "") >= "2026-01-01"]
    risk_recent = [m for m in recent if is_text(m) and is_risk_like(text_of(m))]
    action_recent = [m for m in recent if is_text(m) and is_action_like(text_of(m))]
    if len(risk_recent) > 120:
        return "โครงการอยู่ในสถานะเดินหน้าต่อเนื่อง แต่มีภาระ follow-up สูง โดยเฉพาะงานภาคสนาม IoT/CCTV, Dashboard/API และ BIM ที่เชื่อมโยงหลายกลุ่มสนทนา"
    if len(action_recent) > 120:
        return "โครงการมีความคืบหน้าหลายสายงาน แต่ยังต้องจัดระเบียบ owner, deadline และ closure ของงานค้างให้ชัดเจนขึ้น"
    return "โครงการมีข้อมูลกระจายหลายกลุ่ม ควรใช้รายงานนี้เป็น baseline สำหรับจัดระบบความจำโครงการและติดตามงานต่อ"


def report_executive_summary(messages: List[Dict], out: Path) -> None:
    themes = theme_hits(messages)
    topics = topic_counts(messages)
    sources = source_counts(messages)
    dates = sorted({m.get("date", "") for m in messages if m.get("date")})
    date_range = f"{dates[0]} ถึง {dates[-1]}" if dates else "ไม่พบช่วงวันที่"
    recent_cutoff = "2026-01-01"
    high_risks = candidate_messages(messages, lambda m: is_risk_like(text_of(m)), 12)
    active_initiatives = sorted(THEMES.items(), key=lambda kv: len(themes.get(kv[0], [])), reverse=True)

    rows = []
    for key, meta in active_initiatives[:8]:
        hits = themes.get(key, [])
        srcs = source_counts(hits)
        latest = max((m.get("date", "") for m in hits), default="-")
        rows.append([meta["label"], f"{len(hits):,}", ", ".join(src for src, _ in srcs.most_common(3)), latest])

    concern_rows = []
    for msg in high_risks[:10]:
        concern_rows.append([
            priority_for(msg, recent_cutoff),
            topic_label(first_topic(msg)),
            msg.get("date", ""),
            snip(msg, 160),
            evidence(msg),
        ])

    lines = [
        "# Executive Summary",
        "",
        "## ภาพรวมสถานะโครงการ",
        "",
        summarize_status(messages, themes),
        "",
        f"- ช่วงข้อมูลที่วิเคราะห์: **{date_range}**",
        f"- จำนวนข้อความที่ประมวลผล: **{len(messages):,} ข้อความ**",
        f"- จำนวนกลุ่ม/แหล่งข้อมูล: **{len(sources)} แหล่ง**",
        f"- Workstream ที่พบมากที่สุด: **{', '.join(topic_label(t) for t, _ in topics.most_common(4))}**",
        "",
        "## Main Active Initiatives",
        "",
        markdown_table(["Initiative", "Message hits", "กลุ่มหลัก", "Latest evidence date"], rows),
        "",
        "## Critical Updates / High-Priority Concerns",
        "",
        markdown_table(["Priority", "Workstream", "Date", "ประเด็น", "Evidence"], concern_rows),
        "",
        "## Strategic Overview",
        "",
        "- โครงการมีลักษณะเป็น multi-workstream: Dashboard/API, IoT ภาคสนาม, CCTV/network, BIM/iTwin, VR และงานประสานงาน กนอ. เดินคู่กัน",
        "- ความเสี่ยงหลักไม่ได้อยู่ที่งานใดงานหนึ่งเท่านั้น แต่อยู่ที่การส่งต่อข้อมูลระหว่างทีม เช่น ข้อมูลอุปกรณ์, API, กล้อง, model, meeting feedback และเอกสารตรวจรับ",
        "- ควรยกระดับจากการอ่านข้อความย้อนหลังเป็นระบบ project memory ที่มี owner, due date, status, evidence และ closure note สำหรับทุก action item",
        "- ควรจัดทำ cross-group weekly review เพราะหลายประเด็นเริ่มในกลุ่มหนึ่ง แต่การแก้ไขหรือการยืนยันผลอยู่ในอีกกลุ่มหนึ่ง",
        "",
        "## Executive Recommendations",
        "",
        "1. ตั้ง owner ราย workstream และผู้รับผิดชอบ closure ของ action items อย่างเป็นทางการ",
        "2. สร้างทะเบียนงานค้างกลางจาก `pending_tasks.md` แล้วให้ PM ตรวจยืนยัน owner/status",
        "3. แยก incident ภาคสนาม IoT/CCTV ออกจาก issue ฝั่ง software/dashboard เพื่อไม่ให้ทีมแก้ผิดจุด",
        "4. ใช้ evidence ID ในรายงานเป็นมาตรฐานเวลา escalate หรือตรวจสอบย้อนหลัง",
    ]
    write(out / "executive_summary.md", "\n".join(lines))


def report_pending_tasks(messages: List[Dict], out: Path) -> None:
    recent_cutoff = "2026-01-01"
    actions = candidate_messages(messages, lambda m: is_action_like(text_of(m)) and not any(k in lower_text(m) for k in DONE_HINTS), 80)
    rows = []
    for msg in actions[:60]:
        owner, basis = infer_owner(msg)
        rows.append([
            priority_for(msg, recent_cutoff),
            msg.get("date", ""),
            topic_label(first_topic(msg)),
            owner,
            basis,
            snip(msg, 150),
            "ยืนยัน owner/status/due date และระบุ closure evidence",
            evidence(msg),
        ])

    gap_rows = []
    for msg in candidate_messages(messages, lambda m: contains_any(m, DEPENDENCY_KEYWORDS) or contains_any(m, DEADLINE_KEYWORDS), 30):
        owner, basis = infer_owner(msg)
        gap_rows.append([
            msg.get("date", ""),
            topic_label(first_topic(msg)),
            owner,
            status_hint(msg),
            snip(msg, 160),
            evidence(msg),
        ])

    lines = [
        "# Pending Tasks",
        "",
        "## วิธีอ่านรายงาน",
        "",
        "รายการนี้เป็นการสกัดแบบ analytical first pass จาก LINE exports ทั้งหมด ไม่ใช่ทะเบียนงานที่ผ่านการยืนยันโดย PM แล้ว รายการที่มี owner เป็นการอนุมานจากผู้ส่งข้อความหรือ @mention และควรตรวจยืนยันอีกครั้ง",
        "",
        "## Open Tasks / Follow-Up Candidates",
        "",
        markdown_table(["Priority", "Date", "Workstream", "Inferred owner", "Owner basis", "Task candidate", "Suggested next action", "Evidence"], rows),
        "",
        "## Missing Follow-Ups / Ownership Gaps",
        "",
        markdown_table(["Date", "Workstream", "Possible owner", "Status hint", "Gap / dependency", "Evidence"], gap_rows),
        "",
        "## Operational Notes",
        "",
        "- รายการที่มีคำว่า `รอ`, `ขอข้อมูล`, `ประสาน`, `ภายใน`, `ก่อน`, `นัด` ควรถูกแปลงเป็น action item ที่มี due date",
        "- งานที่อ้างถึงหลายทีมควรมี owner เดียวสำหรับการปิดงาน แม้ execution จะต้องพึ่งหลายฝ่าย",
        "- ข้อความที่เป็นเพียงการนัดประชุมควรเชื่อมกับ outcome หลังประชุม มิฉะนั้นจะกลายเป็น follow-up gap",
    ]
    write(out / "pending_tasks.md", "\n".join(lines))


def report_project_timeline(messages: List[Dict], out: Path) -> None:
    important = candidate_messages(
        messages,
        lambda m: contains_any(m, DEADLINE_KEYWORDS) or contains_any(m, PROGRESS_KEYWORDS) or is_decision_like(text_of(m)) or is_risk_like(text_of(m)),
        140,
    )
    important.sort(key=date_key)
    rows = []
    for msg in important:
        event_type = "Update"
        if is_risk_like(text_of(msg)):
            event_type = "Issue/Risk"
        if is_decision_like(text_of(msg)):
            event_type = "Decision/Agreement"
        if contains_any(msg, DEADLINE_KEYWORDS):
            event_type = "Schedule/Deadline"
        rows.append([
            msg.get("date", ""),
            msg.get("time", ""),
            event_type,
            msg.get("source_id", ""),
            topic_label(first_topic(msg)),
            snip(msg, 170),
            evidence(msg),
        ])

    lines = [
        "# Project Timeline",
        "",
        "## Chronological Project Events",
        "",
        markdown_table(["Date", "Time", "Type", "Group", "Workstream", "Event / schedule reference", "Evidence"], rows),
        "",
        "## Timeline Interpretation",
        "",
        "- ช่วงต้นของข้อมูลเน้นการตั้งโจทย์ระบบ Digital Twin, Dashboard, API และการรับข้อมูลจากทีมที่เกี่ยวข้อง",
        "- ช่วงกลางมีการแก้ไขหน้าเว็บ, deploy, ตรวจสอบข้อมูลจากภาคสนาม และติดตามปัญหา CCTV/IoT อย่างต่อเนื่อง",
        "- ช่วงปลายข้อมูลมีสัญญาณงานส่งมอบ/อบรม/ตรวจรับเพิ่มขึ้น ทำให้ความเสี่ยงเรื่องข้อมูลเพี้ยน, offline และ missing follow-up สำคัญขึ้น",
        "- ควรแปลงรายการ schedule ในรายงานนี้เป็น calendar/milestone registry แยกจาก chat เพื่อป้องกันการหลุดนัดหรือไม่ปิด outcome หลังประชุม",
    ]
    write(out / "project_timeline.md", "\n".join(lines))


def report_decision_log(messages: List[Dict], out: Path) -> None:
    decisions = candidate_messages(messages, lambda m: is_decision_like(text_of(m)), 70)
    rows = []
    for msg in decisions[:60]:
        rows.append([
            msg.get("date", ""),
            msg.get("source_id", ""),
            topic_label(first_topic(msg)),
            snip(msg, 160),
            "อาจเป็น decision/agreement หรือ confirmation; ต้องยืนยันว่าเป็นมติสุดท้ายหรือเพียง acknowledgement",
            "ส่งผลต่อแผนงาน, scope, owner หรือการนัดหมายถัดไป",
            evidence(msg),
        ])

    lines = [
        "# Decision Log",
        "",
        "## Important Project Decisions / Agreements",
        "",
        markdown_table(["Date", "Group", "Workstream", "Decision candidate / context", "Uncertainty", "Impact analysis", "Evidence"], rows),
        "",
        "## Decision Management Recommendations",
        "",
        "1. แยก `decision` ออกจาก `รับทราบ` หรือ `โอเค` ที่เป็นเพียง acknowledgement",
        "2. ทุก decision ควรมี owner, วันที่มีผล, scope ที่ได้รับผลกระทบ และ evidence อย่างน้อยหนึ่งรายการ",
        "3. Decision ที่เกี่ยวข้องกับ Dashboard/API, BIM model, หรือข้อมูลภาคสนามควรผูกกับ test/acceptance criteria",
        "4. หาก decision ถูกเปลี่ยนในภายหลัง ควรเพิ่ม supersession note แทนการลบข้อมูลเดิม",
    ]
    write(out / "decision_log.md", "\n".join(lines))


def report_issues_and_blockers(messages: List[Dict], out: Path) -> None:
    risks = candidate_messages(messages, lambda m: is_risk_like(text_of(m)), 90)
    dependency_issues = candidate_messages(messages, lambda m: contains_any(m, DEPENDENCY_KEYWORDS), 40)

    risk_rows = []
    for msg in risks[:60]:
        risk_rows.append([
            priority_for(msg, "2026-01-01"),
            msg.get("date", ""),
            msg.get("source_id", ""),
            topic_label(first_topic(msg)),
            snip(msg, 160),
            status_hint(msg),
            "กำหนด owner, ตรวจ evidence ล่าสุด, ระบุว่าจะปิดงานอย่างไร",
            evidence(msg),
        ])

    dep_rows = []
    for msg in dependency_issues[:30]:
        dep_rows.append([
            msg.get("date", ""),
            msg.get("source_id", ""),
            topic_label(first_topic(msg)),
            snip(msg, 170),
            "ต้องระบุทีมต้นทาง/ปลายทางและ SLA การตอบกลับ",
            evidence(msg),
        ])

    lines = [
        "# Issues and Blockers",
        "",
        "## Active Blockers / Risks",
        "",
        markdown_table(["Severity", "Date", "Group", "Workstream", "Issue / blocker", "Status hint", "Escalation recommendation", "Evidence"], risk_rows),
        "",
        "## Dependency Issues",
        "",
        markdown_table(["Date", "Group", "Workstream", "Dependency signal", "Recommendation", "Evidence"], dep_rows),
        "",
        "## Escalation Themes",
        "",
        "- IoT/CCTV offline ควรมี incident tracker แยกตามนิคม, อุปกรณ์, วันที่เริ่มเสีย, owner, วันที่เข้าพื้นที่ และผลหลังแก้ไข",
        "- Dashboard/API issue ควรแยกสาเหตุว่าเกิดจาก data source, backend/API, frontend display, network/cert/firewall หรือ field device",
        "- BIM/iTwin issue ควรมี version control และ decision log ที่บอกว่า model ไหนเป็น baseline ล่าสุด",
        "- งานประชุมและอบรมควรมี outcome note หลังประชุมทุกครั้ง เพื่อป้องกันการมีแต่ meeting link แต่ไม่มี closure",
    ]
    write(out / "issues_and_blockers.md", "\n".join(lines))


def report_cross_group_analysis(messages: List[Dict], out: Path) -> None:
    counts = theme_counts_by_source(messages)
    rows = []
    for key, meta in THEMES.items():
        counter = counts[key]
        if not counter:
            continue
        groups = [f"{src} ({count})" for src, count in counter.most_common()]
        rows.append([
            meta["label"],
            f"{sum(counter.values()):,}",
            ", ".join(groups[:6]),
            "สูง" if len(counter) >= 3 else "กลาง",
            "ต้องมี owner กลางและ evidence link ระหว่างกลุ่ม" if len(counter) >= 3 else "ติดตามในกลุ่มหลัก",
        ])

    linkage_rows = []
    hits = theme_hits(messages)
    for key, theme_messages in sorted(hits.items(), key=lambda kv: len(kv[1]), reverse=True):
        by_source = defaultdict(list)
        for msg in theme_messages:
            by_source[msg.get("source_id", "")].append(msg)
        if len(by_source) < 2:
            continue
        sample_bits = []
        for src, src_msgs in list(by_source.items())[:4]:
            src_msgs.sort(key=date_key, reverse=True)
            sample_bits.append(f"{src}: {evidence(src_msgs[0])}")
        linkage_rows.append([
            THEMES[key]["label"],
            ", ".join(by_source.keys()),
            "; ".join(sample_bits),
            "ตรวจว่าประเด็นเดียวกันถูกปิดครบทุกกลุ่มหรือยัง",
        ])

    lines = [
        "# Cross-Group Analysis",
        "",
        "## Topic Overlap Between Groups",
        "",
        markdown_table(["Topic", "Total hits", "Groups with evidence", "Coordination risk", "Recommended handling"], rows),
        "",
        "## Information Dependencies / Context Linkage",
        "",
        markdown_table(["Linked topic", "Related groups", "Latest evidence by group", "Coordination gap"], linkage_rows[:30]),
        "",
        "## Coordination Gaps",
        "",
        "- ประเด็น Dashboard/API กระจายทั้งกลุ่ม core team, DTX/PX/กนอ และ office ทำให้มีความเสี่ยงว่า feedback จากกรรมการกับ implementation status ไม่ตรงกัน",
        "- ประเด็น IoT/CCTV ภาคสนามปรากฏทั้งกลุ่มเฉพาะงานและกลุ่ม core team จึงควรใช้ incident ID เดียวกันข้ามกลุ่ม",
        "- ประเด็น BIM และงวดงานควรเชื่อมระหว่างกลุ่ม BIM, กลุ่มเร่งรัดงาน และกลุ่ม stakeholder เพื่อเห็นทั้ง technical progress และ commercial/acceptance impact",
        "- Meeting links จำนวนมากควรถูกผูกกับ minutes/outcomes เพื่อไม่ให้การประสานงานหยุดอยู่ที่การนัดหมาย",
    ]
    write(out / "cross_group_analysis.md", "\n".join(lines))


def report_knowledge_map(messages: List[Dict], out: Path) -> None:
    themes = theme_hits(messages)
    sources = source_counts(messages)
    rows = []
    for key, meta in sorted(THEMES.items(), key=lambda kv: len(themes.get(kv[0], [])), reverse=True):
        hits = themes.get(key, [])
        srcs = source_counts(hits)
        latest = max((m.get("date", "") for m in hits), default="-")
        rows.append([
            meta["label"],
            ", ".join(src for src, _ in srcs.most_common(4)),
            f"{len(hits):,}",
            latest,
            "เชื่อมกับ " + ", ".join(t for t, _ in topic_counts(hits).most_common(3)) if hits else "-",
        ])

    group_rows = []
    for src, count in sources.most_common():
        src_msgs = [m for m in messages if m.get("source_id") == src]
        group_rows.append([
            src,
            f"{count:,}",
            ", ".join(topic_label(t) for t, _ in topic_counts(src_msgs).most_common(3)),
            max((m.get("date", "") for m in src_msgs), default="-"),
        ])

    lines = [
        "# Knowledge Map",
        "",
        "## Project Knowledge Graph แบบ Markdown",
        "",
        "```text",
        "Digital Twin / IEAT Project",
        "├─ Dashboard / Web / API",
        "│  ├─ frontend display comments",
        "│  ├─ API / BigData / production deploy",
        "│  └─ water level, pump, air quality, CCTV display",
        "├─ Field Systems",
        "│  ├─ IoT sensors / PM-CM / SLA",
        "│  ├─ CCTV cameras / RTSP / firewall / cert / domain",
        "│  └─ site incidents by industrial estate",
        "├─ BIM / iTwin / 3D Model",
        "│  ├─ 13 estates model delivery",
        "│  ├─ point cloud / Revit / baseline model",
        "│  └─ review meetings and acceptance comments",
        "├─ VR Command Center",
        "│  ├─ prototype / EXE / APK / POC",
        "│  └─ stakeholder demonstration dependency",
        "├─ Stakeholder Coordination",
        "│  ├─ กนอ. / committee / executives / estates",
        "│  ├─ meeting cadence / training / review",
        "│  └─ official communication and follow-up",
        "└─ Commercial / Contract / Acceptance",
        "   ├─ งวดงาน / ตรวจรับ / ส่งมอบ",
        "   ├─ quotation / PO / payment",
        "   └─ evidence required for acceptance",
        "```",
        "",
        "## Components / Teams / Dependencies",
        "",
        markdown_table(["Component / domain", "Main groups", "Hits", "Latest date", "Relationship"], rows),
        "",
        "## Group Roles",
        "",
        markdown_table(["LINE group/source", "Messages", "Main knowledge domains", "Latest date"], group_rows),
        "",
        "## Operational Context",
        "",
        "- `core-team_-digital-t` เป็นศูนย์รวมประเด็น cross-workstream และควรใช้เป็นแหล่งตรวจภาพรวม",
        "- `dtx-px-กนอ` เชื่อมงาน implementation, meeting, API/web และ feedback จากฝั่ง กนอ.",
        "- `กนอ-ดิทโต้-iot` มีน้ำหนักสูงสำหรับ field operations, IoT/CCTV incidents และ preparation/ส่งมอบ",
        "- กลุ่ม BIM และเร่งรัดงาน BIM ควรเชื่อมกับ decision log และ commercial acceptance เพราะมีผลต่อ milestone/ngod งาน",
        "- กลุ่ม VR ควรเชื่อมกับ stakeholder demo และ scope ของ command center",
    ]
    write(out / "knowledge_map.md", "\n".join(lines))


def main() -> None:
    root = Path(".")
    messages_path = root / "data" / "normalized_messages.jsonl"
    reports_dir = ensure_dir(root / "reports")
    messages = load_messages(messages_path)

    report_executive_summary(messages, reports_dir)
    report_pending_tasks(messages, reports_dir)
    report_project_timeline(messages, reports_dir)
    report_decision_log(messages, reports_dir)
    report_issues_and_blockers(messages, reports_dir)
    report_cross_group_analysis(messages, reports_dir)
    report_knowledge_map(messages, reports_dir)

    print(json.dumps({
        "status": "generated",
        "message_count": len(messages),
        "reports": [
            "reports/executive_summary.md",
            "reports/pending_tasks.md",
            "reports/project_timeline.md",
            "reports/decision_log.md",
            "reports/issues_and_blockers.md",
            "reports/cross_group_analysis.md",
            "reports/knowledge_map.md",
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
