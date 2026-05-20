// Minimal LINE Messaging API webhook -> Google Sheet logger.
// Use only after group consent is obtained.
// Deploy as Google Apps Script Web App: Execute as Me, Who has access Anyone.

function doPost(e) {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();

  if (!e || !e.postData || !e.postData.contents) {
    return ContentService.createTextOutput('NO DATA');
  }

  const body = JSON.parse(e.postData.contents);
  const events = body.events || [];

  events.forEach(function(event) {
    const source = event.source || {};
    const msg = event.message || {};
    let text = '';
    let type = 'unknown';

    if (event.type === 'message') {
      type = msg.type || 'unknown';
      text = msg.text || '[' + type + ']';
    } else {
      type = event.type || 'system';
      text = '[' + type + ']';
    }

    sheet.appendRow([
      new Date(),
      source.type || '',
      source.groupId || source.roomId || '',
      source.userId || '',
      type,
      text
    ]);
  });

  return ContentService.createTextOutput('OK');
}
