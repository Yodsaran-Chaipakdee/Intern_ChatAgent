# Project Secretary Starter Kit

ชุดเริ่มต้นสำหรับทำ AI เลขาโครงการใน Codex โดยใช้แนวคิด LINE export → normalized messages → persistent markdown wiki → project reports.

## ใช้งานเร็วที่สุด

1. เปิด repo นี้ใน Codex
2. วางไฟล์ LINE export `.txt` ไว้ใน:

```text
raw/line-exports/
```

3. สั่ง Codex หรือรันเอง:

```bash
python scripts/parse_line_exports.py --input raw/line-exports --output data
python scripts/generate_first_pass.py --messages data/normalized_messages.jsonl --out .
```

4. ดูผลลัพธ์ที่:

```text
reports/initial-project-brief.md
reports/open-actions-first-pass.md
wiki/index.md
wiki/groups/
wiki/topics/
```

## Prompt แรกที่ควรใส่ใน Codex

เปิดไฟล์ `prompts/codex-start-prompt.md` แล้ว copy ไปวางใน Codex ได้เลย

## ข้อมูลจริงควรวางตรงไหน

- LINE export txt: `raw/line-exports/`
- Google Sheet / CSV log: `raw/line-logs/`
- meeting notes: `raw/meeting-notes/`
- เอกสารประกอบ: `raw/documents/`

## สิ่งที่ยังไม่ควรทำทันที

- อย่าเริ่มจาก dashboard
- อย่าเริ่มจาก database
- อย่าเชื่อม live LINE bot ก่อนมี consent และ policy
- อย่า commit password/token/ข้อมูลส่วนบุคคลขึ้น public repo

## Live LINE bot

ถ้าจะทำ live LINE bot ภายหลัง ให้ดูตัวอย่างใน:

```text
integrations/google-apps-script-line-webhook.gs
integrations/line-consent-notice.md
```

## หมายเหตุเรื่อง privacy

รายงานที่ generator สร้างจะพยายาม redact ข้อมูลเสี่ยง เช่น password, token, เบอร์โทรศัพท์ และ URL บางประเภท แต่ raw source ยังเก็บตามจริงเพื่อ audit ได้ จึงต้องเก็บ raw logs ในพื้นที่ปลอดภัยเท่านั้น
