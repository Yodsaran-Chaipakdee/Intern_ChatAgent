import json
import sys
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_daily_ingest import load_state, write_state


class DailyIngestStateTests(unittest.TestCase):
    def test_state_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data" / "daily_ingest_state.json"
            state = {"last_success_date": "2026-05-16", "message_count": 12}
            write_state(path, state)

            self.assertEqual(load_state(path), state)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), state)

    def test_missing_state_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_state(Path(tmp) / "missing.json"), {})


if __name__ == "__main__":
    unittest.main()
