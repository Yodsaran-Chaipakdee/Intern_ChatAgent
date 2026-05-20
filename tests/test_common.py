import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from common import classify_topics, is_decision_like, is_risk_like, redact, slugify


class CommonTests(unittest.TestCase):
    def test_slugify(self):
        self.assertIn("sample", slugify("[LINE] Chat in Sample.txt"))

    def test_topic_classifier(self):
        topics = classify_topics("กล้อง CCTV ต้อง config RTSP firewall")
        self.assertIn("cctv-camera-network", topics)

    def test_topic_classifier_does_not_treat_team_cm_as_iot_cm(self):
        topics = classify_topics("ทาง TEAM-CM พร้อมส่งไฟล์ BIM ให้ตรวจสอบ")
        self.assertNotIn("iot-pm-cm-sla", topics)

    def test_risk_classifier_avoids_installation_false_positive(self):
        self.assertFalse(is_risk_like("ทีมเข้าติดตั้งอุปกรณ์เรียบร้อยแล้ว"))
        self.assertTrue(is_risk_like("ระบบยังติดปัญหาและข้อมูลไม่ขึ้น"))

    def test_decision_classifier_avoids_short_acknowledgement(self):
        self.assertFalse(is_decision_like("Ok"))
        self.assertFalse(is_decision_like("รับทราบครับ"))
        self.assertTrue(is_decision_like("ตกลงให้ใช้แนวทางนี้สำหรับการแก้ไขหน้าเว็บ"))

    def test_redaction(self):
        text = "Password: secret123 โทร 085 535 5965"
        out = redact(text)
        self.assertIn("[REDACTED_PASSWORD]", out)
        self.assertIn("[REDACTED_PHONE]", out)
        self.assertNotIn("secret123", out)


if __name__ == "__main__":
    unittest.main()
