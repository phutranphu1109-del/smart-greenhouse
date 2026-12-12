// F01 / T06 – capacitive soil sensor: average 10 ADC samples, convert to 0–100 %.
#include "soil_node.h"

int soil_read_raw() {
  long sum = 0;
  for (int i = 0; i < SOIL_SAMPLES; i++) {
    sum += analogRead(SOIL_PIN);
    delay(5);   // samples a bit apart so we average real noise, not one instant
  }
  return sum / SOIL_SAMPLES;
}

float soil_raw_to_percent(int raw) {
  // Capacitive sensors read HIGH when dry and LOW when wet, so the map is "reversed".
  float pct = 100.0f * (SOIL_RAW_DRY - raw) / (float)(SOIL_RAW_DRY - SOIL_RAW_WET);
  return constrain(pct, 0.0f, 100.0f);
}
