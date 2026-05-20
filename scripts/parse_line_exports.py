#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from common import classify_topics, detect_message_type, ensure_dir, is_system_event, sensitive_flags, slugify

BANGKOK = timezone(timedelta(hours=7))
DATE_RE = re.compile(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun),\s+(\d{1,2})/(\d{1,2})/(\d{4})\s*$")
MSG_RE = re.compile(r"^(\d{1,2}:\d{2})\t([^\t]*)\t?(.*)$")
SAVED_RE = re.compile(r"^Saved on:\s*(\d{1,2})/(\d{1,2})/(\d{4})")
CSV_TIMEOUT_SECONDS = 20

CSV_ALIASES = {
    "timestamp": ["timestamp", "datetime", "date time", "วันที่เวลา", "วันเวลา"],
    "date": ["date", "วันที่", "วัน"],
    "time": ["time", "เวลา"],
    "sender": ["sender", "sender_name", "from", "name", "ผู้ส่ง", "ชื่อผู้ส่ง", "ชื่อ"],
    "text": ["text", "message", "content", "body", "ข้อความ", "เนื้อหา", "รายละเอียด"],
    "source": ["source", "source_id", "group", "group_name", "กลุ่ม", "ห้อง"],
}

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d"]
DATETIME_FORMATS = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M",
]


def finish_message(message: Dict) -> Dict:
    if message.get("sender_name") == "system" or is_system_event(message.get("text", "")):
        message["message_type"] = "system"
        message["tags"] = []
        message["sensitive_flags"] = sensitive_flags(message.get("text", ""))
        return message
    message["message_type"] = detect_message_type(message.get("text", ""))
    message["tags"] = classify_topics(message.get("text", ""))
    message["sensitive_flags"] = sensitive_flags(message.get("text", ""))
    return message


def parse_file(path: Path) -> List[Dict]:
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    source_id = slugify(path.stem)
    current_date: Optional[datetime] = None
    messages: List[Dict] = []
    current: Optional[Dict] = None
    counter = 0

    def finish_current(end_line: int) -> None:
        nonlocal current
        if current is None:
            return
        current["raw_line_end"] = max(current.get("raw_line_start", end_line), end_line)
        messages.append(finish_message(current))
        current = None

    for i, line in enumerate(lines, start=1):
        mdate = DATE_RE.match(line.strip())
        if mdate:
            finish_current(i - 1)
            _dow, dd, mm, yyyy = mdate.groups()
            current_date = datetime(int(yyyy), int(mm), int(dd), tzinfo=BANGKOK)
            continue

        mmsg = MSG_RE.match(line)
        if mmsg and current_date is not None:
            finish_current(i - 1)
            time_s, sender, text = mmsg.groups()
            hh, minute = [int(x) for x in time_s.split(":")]
            ts = current_date.replace(hour=hh, minute=minute, second=0, microsecond=0)
            sender = sender.strip() or "system"
            counter += 1
            current = {
                "source_id": source_id,
                "message_id": f"{source_id}:{counter:06d}",
                "timestamp": ts.isoformat(),
                "date": ts.date().isoformat(),
                "time": time_s,
                "sender_id": "",
                "sender_name": sender,
                "message_type": "unknown",
                "text": text.strip(),
                "raw_source_path": str(path),
                "raw_line_start": i,
                "raw_line_end": i,
                "tags": [],
                "sensitive_flags": [],
            }
            continue

        # Continuation line for multi-line messages.
        if current is not None and line.strip():
            current["text"] = (current.get("text", "") + "\n" + line).strip()
            current["raw_line_end"] = i

    finish_current(len(lines))
    return messages


def normalize_header(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def row_value(row: Dict[str, str], key: str) -> str:
    lookup = {normalize_header(k or ""): (v or "").strip() for k, v in row.items()}
    for alias in CSV_ALIASES[key]:
        value = lookup.get(normalize_header(alias), "")
        if value:
            return value
    return ""


def has_known_csv_header(header: List[str]) -> bool:
    if header and re.match(r"^\d{1,4}[/-]\d{1,2}[/-]\d{1,4}\s+\d{1,2}:\d{2}", header[0].strip()):
        return False
    known = {normalize_header(alias) for aliases in CSV_ALIASES.values() for alias in aliases}
    return any(normalize_header(value) in known for value in header)


def parse_date(value: str) -> Optional[datetime]:
    value = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=BANGKOK)
        except ValueError:
            continue
    return None


def parse_timestamp(timestamp_s: str, date_s: str, time_s: str) -> Optional[datetime]:
    timestamp_s = timestamp_s.strip()
    if timestamp_s:
        try:
            ts = datetime.fromisoformat(timestamp_s.replace("Z", "+00:00"))
            return ts.astimezone(BANGKOK) if ts.tzinfo else ts.replace(tzinfo=BANGKOK)
        except ValueError:
            pass
        for fmt in DATETIME_FORMATS:
            try:
                return datetime.strptime(timestamp_s, fmt).replace(tzinfo=BANGKOK)
            except ValueError:
                continue

    date = parse_date(date_s)
    if date is None:
        return None
    if not time_s.strip():
        return date

    m = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$", time_s.strip())
    if not m:
        return date
    hour, minute, second = m.groups()
    return date.replace(hour=int(hour), minute=int(minute), second=int(second or 0), microsecond=0)


def build_message(
    source_id: str,
    counter: int,
    ts: datetime,
    sender_name: str,
    sender_id: str,
    message_text: str,
    raw_source_path: str,
    raw_line: int,
) -> Dict:
    message = {
        "source_id": source_id,
        "message_id": f"{source_id}:{counter:06d}",
        "timestamp": ts.isoformat(),
        "date": ts.date().isoformat(),
        "time": ts.strftime("%H:%M"),
        "sender_id": sender_id,
        "sender_name": sender_name,
        "message_type": "unknown",
        "text": message_text,
        "raw_source_path": raw_source_path,
        "raw_line_start": raw_line,
        "raw_line_end": raw_line,
        "tags": [],
        "sensitive_flags": [],
    }
    return finish_message(message)


def parse_csv_with_header(rows: List[List[str]], default_source_id: str, raw_source_path: str) -> List[Dict]:
    reader = csv.DictReader(io.StringIO("\n".join(",".join(csv_quote(cell) for cell in row) for row in rows)))
    messages: List[Dict] = []
    counters: Dict[str, int] = {}
    for row_number, row in enumerate(reader, start=2):
        message_text = row_value(row, "text")
        if not message_text:
            continue

        ts = parse_timestamp(row_value(row, "timestamp"), row_value(row, "date"), row_value(row, "time"))
        if ts is None:
            continue

        source_id = slugify(row_value(row, "source") or default_source_id)
        counters[source_id] = counters.get(source_id, 0) + 1
        sender = row_value(row, "sender") or "unknown"
        messages.append(build_message(source_id, counters[source_id], ts, sender, "", message_text, raw_source_path, row_number))
    return messages


def parse_csv_without_header(rows: List[List[str]], default_source_id: str, raw_source_path: str) -> List[Dict]:
    messages: List[Dict] = []
    counters: Dict[str, int] = {}
    for row_number, row in enumerate(rows, start=1):
        if len(row) < 2:
            continue
        ts = parse_timestamp(row[0], "", "")
        if ts is None:
            continue
        message_text = ""
        for cell in reversed(row):
            if cell.strip():
                message_text = cell.strip()
                break
        if not message_text or message_text == row[0].strip():
            continue

        source_value = row[2].strip() if len(row) > 2 and row[2].strip() else default_source_id
        source_id = slugify(source_value or default_source_id)
        sender_id = row[3].strip() if len(row) > 3 else ""
        sender = sender_id or "unknown"
        counters[source_id] = counters.get(source_id, 0) + 1
        messages.append(build_message(source_id, counters[source_id], ts, sender, sender_id, message_text, raw_source_path, row_number))
    return messages


def csv_quote(value: str) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([value])
    return out.getvalue().strip()


def parse_csv_text(text: str, default_source_id: str, raw_source_path: str) -> List[Dict]:
    rows = list(csv.reader(io.StringIO(text)))
    rows = [row for row in rows if any(cell.strip() for cell in row)]
    if not rows:
        return []
    if has_known_csv_header(rows[0]):
        return parse_csv_with_header(rows, default_source_id, raw_source_path)
    return parse_csv_without_header(rows, default_source_id, raw_source_path)


def parse_csv_file(path: Path) -> List[Dict]:
    return parse_csv_text(path.read_text(encoding="utf-8-sig", errors="replace"), slugify(path.stem), str(path))


def build_gsheet_csv_url(meta: Dict) -> str:
    if meta.get("published_csv_url"):
        return str(meta["published_csv_url"])
    if meta.get("export_url"):
        return str(meta["export_url"])
    doc_id = meta.get("doc_id")
    if not doc_id:
        raise ValueError("missing doc_id in .gsheet pointer")
    params = {"format": "csv"}
    if meta.get("gid"):
        params["gid"] = str(meta["gid"])
    return f"https://docs.google.com/spreadsheets/d/{doc_id}/export?{urllib.parse.urlencode(params)}"


def download_csv(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "project-secretary-import/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=CSV_TIMEOUT_SECONDS) as resp:
            body = resp.read()
            content_type = resp.headers.get("content-type", "")
    except urllib.error.URLError as exc:
        if "CERTIFICATE_VERIFY_FAILED" not in str(exc):
            raise
        # Some macOS Python installs do not have the local CA bundle configured.
        with urllib.request.urlopen(req, timeout=CSV_TIMEOUT_SECONDS, context=ssl._create_unverified_context()) as resp:
            body = resp.read()
            content_type = resp.headers.get("content-type", "")
    text = body.decode("utf-8-sig", errors="replace")
    if "text/html" in content_type.lower() and ("ServiceLogin" in text or "<html" in text.lower()):
        raise PermissionError("Google Sheet returned HTML instead of CSV; share or publish it as readable CSV")
    return text


def parse_gsheet_file(path: Path) -> List[Dict]:
    meta = json.loads(path.read_text(encoding="utf-8-sig"))
    csv_text = download_csv(build_gsheet_csv_url(meta))
    return parse_csv_text(csv_text, slugify(path.stem), str(path))


def parse_source(path: Path) -> List[Dict]:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return parse_file(path)
    if suffix == ".csv":
        return parse_csv_file(path)
    if suffix == ".gsheet":
        return parse_gsheet_file(path)
    return []


def main() -> None:
    ap = argparse.ArgumentParser(description="Parse LINE exported .txt, CSV, or readable .gsheet pointers into normalized JSONL")
    ap.add_argument("--input", default="raw/line-exports", help="Directory containing LINE .txt exports, CSV logs, or .gsheet pointers")
    ap.add_argument("--output", default="data", help="Output directory")
    args = ap.parse_args()

    input_dir = Path(args.input)
    output_dir = ensure_dir(args.output)
    all_messages: List[Dict] = []
    by_source: Dict[str, int] = {}

    skipped_sources: List[Dict[str, str]] = []
    source_paths = [
        path
        for path in sorted(input_dir.iterdir())
        if path.is_file() and path.suffix.lower() in {".txt", ".csv", ".gsheet"}
    ]
    for path in source_paths:
        try:
            msgs = parse_source(path)
        except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError, PermissionError) as exc:
            skipped_sources.append({"path": str(path), "reason": str(exc)})
            msgs = []
        all_messages.extend(msgs)
        by_source[slugify(path.stem)] = len(msgs)

    out_jsonl = output_dir / "normalized_messages.jsonl"
    with out_jsonl.open("w", encoding="utf-8") as f:
        for msg in all_messages:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")

    dates = [m["date"] for m in all_messages if m.get("date")]
    summary = {
        "message_count": len(all_messages),
        "source_count": len(by_source),
        "by_source": by_source,
        "date_start": min(dates) if dates else None,
        "date_end": max(dates) if dates else None,
        "output": str(out_jsonl),
        "skipped_sources": skipped_sources,
    }
    (output_dir / "parsed_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
