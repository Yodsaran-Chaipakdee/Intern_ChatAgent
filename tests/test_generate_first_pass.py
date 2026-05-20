import sys
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_first_pass import make_action_item_pages, make_obsidian_bases, make_open_actions


class FirstPassReportTests(unittest.TestCase):
    def test_open_actions_uses_evidence_reference_and_redacts_sensitive_text(self):
        messages = [
            {
                "source_id": "sample",
                "message_id": "sample:000042",
                "date": "2026-05-15",
                "sender_name": "PM",
                "message_type": "text",
                "text": "รบกวนตรวจสอบ CCTV password: secret123 โทร 085 535 5965",
                "tags": ["cctv-camera-network"],
            }
        ]

        report = make_open_actions(messages)

        self.assertIn("[sample:000042]", report)
        self.assertIn("[REDACTED_PASSWORD]", report)
        self.assertIn("[REDACTED_PHONE]", report)
        self.assertNotIn("secret123", report)
        self.assertNotIn("085 535 5965", report)

    def test_action_item_pages_have_frontmatter_for_obsidian(self):
        messages = [
            {
                "source_id": "sample",
                "message_id": "sample:000042",
                "date": "2026-05-15",
                "time": "09:00",
                "sender_name": "PM",
                "message_type": "text",
                "text": "รบกวนตรวจสอบ CCTV และ firewall",
                "raw_source_path": "raw/line-exports/sample.txt",
                "raw_line_start": 10,
                "raw_line_end": 10,
                "tags": ["cctv-camera-network"],
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_action_item_pages(messages, root)
            files = list((root / "wiki" / "action-items").glob("*.md"))
            self.assertEqual(len(files), 1)
            text = files[0].read_text(encoding="utf-8")
            self.assertIn('type: "action-item"', text)
            self.assertIn('status: "open"', text)
            self.assertIn('priority: "A"', text)
            self.assertIn('"project-secretary"', text)
            self.assertIn("[sample:000042]", text)

    def test_obsidian_base_files_are_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_obsidian_bases(root)
            text = (root / "wiki" / "bases" / "open-actions.base").read_text(encoding="utf-8")
            self.assertIn('file.inFolder("wiki/action-items")', text)
            self.assertIn("type: table", text)


if __name__ == "__main__":
    unittest.main()
