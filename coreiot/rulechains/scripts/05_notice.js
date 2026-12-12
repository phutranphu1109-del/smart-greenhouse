// F03 / T12 – Script transform "Water-soon notice" -> save attributes (server scope).
// Dashboard shows the `notice` attribute; it clears itself when the prediction changes.
var text = '';
if (msg.prediction == 'water_soon') {
    text = 'Will need water soon';
    if (msg.hours_to_water != null) {
        text = text + ' (~' + msg.hours_to_water + ' h)';
    }
}
return {msg: {notice: text}, metadata: metadata, msgType: 'POST_ATTRIBUTES_REQUEST'};
