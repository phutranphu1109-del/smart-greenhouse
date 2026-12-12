// F05 / T13 – "Alarm details builder" for the create-alarm nodes (shows the value in the alarm).
var details = {};
if (metadata.prevAlarmDetails != null) {
    details = JSON.parse(metadata.prevAlarmDetails);
}
if (msg.temperature != null) {
    details.temperature = msg.temperature;
}
if (msg.tank_empty != null) {
    details.tank_empty = msg.tank_empty;
}
return details;
