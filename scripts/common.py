from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Dict, Iterable, List

TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "cctv-camera-network": [
        "cctv", "กล้อง", "camera", "rtsp", "forward port", "forword port", "firewall", "ssl", "cert", "domain", "โดเมน", "onvif"
    ],
    "iot-pm-cm-sla": [
        "iot", "sensor", "เซ็นเซอร์", "battery", "แบต", "pm-cm", "sla", "offline", "ออฟไลน์", "water level", "ระดับน้ำ", "weather", "คุณภาพอากาศ", "monitoring", "things on net"
    ],
    "bim-3d-model": [
        "bim", "revit", "point cloud", "pointcloud", "point-cloud", "itwin", "lod", "โมเดล", "model", "ถนน", "คลอง", "curb", "footpath", "13 นิคม"
    ],
    "dashboard-web-api": [
        "dashboard", "แดชบอร์ด", "web", "เว็บ", "website", "api", "bigdata", "grafana", "database", "frontend", "backend", "production", "deploy", "qa", "bod", "cod", "pump", "ปั๊ม"
    ],
    "vr-command-center": [
        "vr", "virtual", "command center", "exe", "apk", "prototype", "quotation", "core polygon", "poc"
    ],
    "stakeholder-coordination": [
        "กนอ", "คณะกรรมการ", "ชาวบ้าน", "นิคม", "ผู้บริหาร", "ผอ", "หน้างาน", "หนังสือ", "ประสาน", "ประชุม", "กรรมการ"
    ],
    "commercial-contract-admin": [
        "quotation", "purchase order", "contract", "สัญญา", "วางบิล", "ใบเสนอราคา", "งวด", "ตรวจรับ", "จ่าย", "payment", "invoice", "ราคา"
    ],
}

ACTION_KEYWORDS = [
    "รบกวน", "ฝาก", "ช่วย", "ขอ", "ติดตาม", "ตรวจสอบ", "แก้ไข", "ส่ง", "นัด", "ประสาน", "อัพเดท", "update", "follow up", "please"
]
RISK_KEYWORDS = [
    "ติดปัญหา", "ติดขัด", "ติดเรื่อง", "ยังติด", "ปัญหา", "เสี่ยง", "ไม่ขึ้น", "ไม่ได้", "เสีย", "offline", "ออฟไลน์", "ล่าช้า", "delay", "ไม่ทัน", "block", "blocked", "กังวล", "กระทบ"
]
DECISION_STRONG_KEYWORDS = [
    "สรุป", "ตกลง", "มติ", "อนุมัติ", "ยืนยันนัดหมาย", "ยืนยันว่า", "ตัดสินใจ", "confirm", "confirmed", "cf"
]
DECISION_CONFIRM_KEYWORDS = [
    "รับทราบ", "โอเค", "ok", "ได้ครับ"
]
DECISION_CONTEXT_KEYWORDS = [
    "ประชุม", "นัด", "ส่งมอบ", "ตรวจรับ", "แก้ไข", "ปรับ", "ใช้", "เลือก", "แนวทาง", "กำหนด", "deadline", "งวด"
]

SECRET_PATTERNS = [
    ("password", re.compile(r"(?i)(pass(word)?|pwd|รหัส)\s*[:=]?\s*([^\s,;]+)")),
    ("token", re.compile(r"(?i)(access[_ -]?token|api[_ -]?key|secret)\s*[:=]?\s*([^\s,;]+)")),
    ("phone", re.compile(r"(?<!\d)(0\d{1,2}[- ]?\d{3}[- ]?\d{4})(?!\d)")),
]
URL_PATTERN = re.compile(r"https?://\S+")


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def slugify(value: str, fallback: str = "source") -> str:
    value = unicodedata.normalize("NFKC", value).strip()
    value = re.sub(r"\[LINE\]\s*Chat\s*(history\s*)?in\s*", "", value, flags=re.I)
    value = re.sub(r"\.[a-zA-Z0-9]+$", "", value)
    value = re.sub(r"[^\w\u0E00-\u0E7F]+", "-", value, flags=re.UNICODE)
    value = value.strip("-_ ").lower()
    return value or fallback


def classify_topics(text: str) -> List[str]:
    t = text.lower()
    out = []
    for topic, kws in TOPIC_KEYWORDS.items():
        if any(kw.lower() in t for kw in kws):
            out.append(topic)
    return out


def is_system_event(text: str) -> bool:
    stripped = text.strip().lower()
    return bool(re.search(r"\b(added|removed|changed the group's name|unsent a message|left the group)\b", stripped))


def detect_message_type(text: str) -> str:
    stripped = text.strip().lower()
    if stripped == "[file]":
        return "file"
    if stripped == "[photo]":
        return "photo"
    if stripped == "[video]":
        return "video"
    if stripped == "[sticker]":
        return "sticker"
    if not text.strip():
        return "unknown"
    return "text"


def sensitive_flags(text: str) -> List[str]:
    flags = []
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            flags.append(name)
    return sorted(set(flags))


def redact(text: str, redact_urls: bool = False) -> str:
    out = text
    out = re.sub(r"(?i)(pass(word)?|pwd|รหัส)\s*[:=]?\s*([^\s,;]+)", r"\1: [REDACTED_PASSWORD]", out)
    out = re.sub(r"(?i)(access[_ -]?token|api[_ -]?key|secret)\s*[:=]?\s*([^\s,;]+)", r"\1: [REDACTED_TOKEN]", out)
    out = re.sub(r"(?<!\d)(0\d{1,2}[- ]?\d{3}[- ]?\d{4})(?!\d)", "[REDACTED_PHONE]", out)
    if redact_urls:
        out = URL_PATTERN.sub("[REDACTED_URL]", out)
    return out


def is_action_like(text: str) -> bool:
    tl = text.lower()
    return any(k.lower() in tl for k in ACTION_KEYWORDS)


def is_risk_like(text: str) -> bool:
    tl = text.lower()
    return any(k.lower() in tl for k in RISK_KEYWORDS)


def is_decision_like(text: str) -> bool:
    tl = text.lower()
    if any(k.lower() in tl for k in DECISION_STRONG_KEYWORDS):
        return True
    if any(k.lower() in tl for k in DECISION_CONFIRM_KEYWORDS):
        return len(tl.strip()) >= 30 and any(k.lower() in tl for k in DECISION_CONTEXT_KEYWORDS)
    return False


def short_snippet(text: str, limit: int = 150) -> str:
    one = " ".join(text.split())
    one = redact(one)
    return one if len(one) <= limit else one[: limit - 1] + "…"
