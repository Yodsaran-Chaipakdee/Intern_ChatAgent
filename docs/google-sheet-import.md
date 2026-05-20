# Google Sheet Import

`.gsheet` files in Google Drive for Desktop are pointer files, not spreadsheet data. The importer reads the `doc_id` inside the pointer and downloads CSV from Google Sheets when the sheet is readable.

## Required Google Sheet setting

Use one of these options:

1. Share the spreadsheet as `Anyone with the link` -> `Viewer`.
2. Or use `File` -> `Share` -> `Publish to web` and publish the target sheet as CSV.

Option 1 is easiest. Option 2 is more stable for unattended automation, but it makes the published sheet reachable by its publish URL.

## Multiple tabs

If the data is not on the first tab, add a `gid` field to the `.gsheet` pointer or use an `export_url` / `published_csv_url`.

Example:

```json
{
  "doc_id": "your-google-sheet-id",
  "gid": "123456789"
}
```

Google Drive for Desktop may overwrite `.gsheet` pointer files. If that happens, use a normal `.csv` export or a published CSV URL workflow instead.

## Expected CSV columns

The importer accepts these common headers:

- timestamp: `timestamp`, `datetime`, `วันที่เวลา`
- date: `date`, `วันที่`
- time: `time`, `เวลา`
- sender: `sender`, `name`, `ผู้ส่ง`, `ชื่อ`
- text: `message`, `text`, `ข้อความ`, `รายละเอียด`
- source/group: `group`, `source`, `กลุ่ม`

At minimum, each row needs message text plus either `timestamp` or `date`.
