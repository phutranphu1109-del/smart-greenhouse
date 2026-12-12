// F04, F05 / T12, T13 – one-line script filters used in the chain (each is its own node).
// != null works in both TBEL and JS (JS: also catches undefined).

// "Has prediction?"   (Pot telemetry)
return msg.prediction != null;

// "Temp > 35?"        (Climate telemetry; True -> create alarm, False -> next filter)
return msg.temperature != null && msg.temperature > 35;

// "Temp < 33?"        (clear the alarm with 2 °C hysteresis so it doesn't flicker)
return msg.temperature != null && msg.temperature < 33;

// "Tank message?"     (Relays telemetry)
return msg.tank_empty != null;

// "Tank empty?"
return msg.tank_empty == true;
