// F05 / T13 – Script transform "Telegram message", then a "rest api call" node:
//   POST https://api.telegram.org/bot${botToken}/sendMessage
// botToken and chatId come from TENANT server attributes telegramBotToken / telegramChatId
// (fetched by a "tenant attributes" node just before this one), so no secret is in the chain JSON.
// The create-alarm node outputs the alarm itself as msg; deviceName is in metadata.
var name = 'device';
if (metadata.deviceName != null) {
    name = metadata.deviceName;
}
var text = 'Greenhouse alarm: ' + msg.type + ' on ' + name + ' (' + msg.severity + ')';
if (msg.details != null && msg.details.temperature != null) {
    text = text + ' - ' + msg.details.temperature + ' C';
}
return {msg: {chat_id: metadata.chatId, text: text}, metadata: metadata, msgType: msgType};
