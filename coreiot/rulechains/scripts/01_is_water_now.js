// F04 / T12 – Script filter "Water now + 30 min passed + tank ok?"
// Runs after "originator attributes" (server: lastWatered) and "tenant attributes" (tankEmpty).
// Metadata values are strings. Written so it runs as TBEL (CoreIOT default) and as JS:
// use != null (not undefined) and the message time metadata.ts (TBEL has no Date.now()).
// parseFloat, not parseInt: TBEL parseInt is 32-bit and overflows on ms timestamps.
var last = 0;
if (metadata.ss_lastWatered != null) {
    last = parseFloat(metadata.ss_lastWatered);
}
var now = parseFloat(metadata.ts);
var tankEmpty = metadata.tankEmpty == 'true';
return msg.prediction == 'water_now' && (now - last) > 1800000 && !tankEmpty;
