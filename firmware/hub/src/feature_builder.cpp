// F03 / T04 – build the 6 model inputs. MUST match ai/data_tool/common.py add_features():
//   0 moisture, 1 moisture_rate (%/h over 30 min), 2 temperature, 3 humidity, 4 light (lux),
//   5 minutes_since_watering (capped at 1440, also when never watered).
// Normalisation with the training mean/std happens in inference.cpp (it owns model.h).
#include "hub.h"

static const uint32_t WINDOW_MS = BUFFER_MINUTES * 60UL * 1000UL;
static const float MAX_MINUTES = 1440;

bool build_features(int pot, float out[6]) {
  if (!climate.valid) return false;   // no Tasmota data yet

  PotState& s = pots[pot];
  Reading newest, oldest;
  portENTER_CRITICAL(&pot_mux);
  if (s.count == 0) {
    portEXIT_CRITICAL(&pot_mux);
    return false;
  }
  newest = s.buf[(s.head - 1 + POT_BUFFER_SIZE) % POT_BUFFER_SIZE];
  oldest = newest;
  // Walk back to the oldest reading that is still inside the 30-min window.
  for (int i = 1; i < s.count; i++) {
    Reading r = s.buf[(s.head - 1 - i + 2 * POT_BUFFER_SIZE) % POT_BUFFER_SIZE];
    if (newest.ms - r.ms > WINDOW_MS) break;
    oldest = r;
  }
  portEXIT_CRITICAL(&pot_mux);

  float dt_h = (newest.ms - oldest.ms) / 3600000.0f;
  float rate = dt_h >= 5.0f / 60.0f ? (newest.moisture - oldest.moisture) / dt_h : 0.0f;

  float minutes = MAX_MINUTES;
  if (last_pump_ms != 0) minutes = min((millis() - last_pump_ms) / 60000.0f, MAX_MINUTES);

  out[0] = newest.moisture;
  out[1] = rate;
  out[2] = climate.temperature;
  out[3] = climate.humidity;
  out[4] = climate.light;
  out[5] = minutes;
  return true;
}
