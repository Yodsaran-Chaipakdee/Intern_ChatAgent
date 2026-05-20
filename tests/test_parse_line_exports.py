import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from parse_line_exports import build_gsheet_csv_url, parse_csv_text, parse_file


class ParserTests(unittest.TestCase):
    def test_parse_sample_export(self):
        sample = ROOT / "tests" / "fixtures" / "synthetic-line-export.txt"
        messages = parse_file(sample)
        self.assertGreaterEqual(len(messages), 5)
        self.assertEqual(messages[0]["date"], "2026-05-15")
        self.assertTrue(messages[0]["message_id"].endswith("000001"))
        tags = set(t for m in messages for t in m.get("tags", []))
        self.assertIn("cctv-camera-network", tags)
        self.assertIn("iot-pm-cm-sla", tags)

    def test_parse_csv_export(self):
        csv_text = (
            "timestamp,sender,message,group\n"
            "2026-05-15 09:00,Tony,รบกวนตรวจ CCTV และ firewall,DTX MD\n"
            "2026-05-15 10:00,PM,IoT offline ต้อง follow up,DTX MD\n"
        )
        messages = parse_csv_text(csv_text, "dtx-md", "raw/line-exports/DTX MD.gsheet")
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["date"], "2026-05-15")
        self.assertEqual(messages[0]["source_id"], "dtx-md")
        self.assertIn("cctv-camera-network", messages[0]["tags"])
        self.assertIn("iot-pm-cm-sla", messages[1]["tags"])

    def test_parse_headerless_google_sheet_export(self):
        csv_text = (
            "5/16/2026 22:27:45,group,Cb5fb64b3,Uab0426f0,เราจะแก้ไขหน้าเว็บ ให้แสดง pointcloud ได้เลย\n"
            "5/16/2026 22:28:00,group,Cb5fb64b3,Uab0426f0,กล้อง CCTV ต้อง follow up\n"
        )
        messages = parse_csv_text(csv_text, "dtx-md", "raw/line-exports/DTX MD.gsheet")
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["date"], "2026-05-16")
        self.assertEqual(messages[0]["source_id"], "cb5fb64b3")
        self.assertEqual(messages[0]["sender_id"], "Uab0426f0")
        self.assertIn("bim-3d-model", messages[0]["tags"])
        self.assertIn("cctv-camera-network", messages[1]["tags"])

    def test_build_gsheet_csv_url(self):
        url = build_gsheet_csv_url({"doc_id": "abc123", "gid": "987"})
        self.assertEqual(url, "https://docs.google.com/spreadsheets/d/abc123/export?format=csv&gid=987")


if __name__ == "__main__":
    unittest.main()
