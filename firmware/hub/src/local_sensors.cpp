// F01, F02 / T06 – sensors wired straight to the hub board (Yolo:Bit kit), shown on its LCD.
// The soil probe stands in for soil node A, and the light sensor for the Tasmota BH1750, while
// we only have one board. Pot A goes through the same buffer as an ESP-NOW packet, so the
// model, MQTT and web page don't know the difference.
#include "hub.h"

#if USE_LOCAL_SENSORS
#include <LiquidCrystal_I2C.h>
#include <Wire.h>
#include "board_pins.h"

static uint32_t last_read_ms = 0;
static uint32_t seq = 0;
static LiquidCrystal_I2C lcd(LCD_I2C_ADDR, 16, 2);
static bool lcd_ok = false;

// One ADC read jumps around by ~20 counts, so average a few.
static int read_avg(int pin) {
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(pin);
  return sum / 16;
}

static float soil_percent(int raw) {
  float pct = (raw - SOIL_RAW_DRY) * 100.0f / (SOIL_RAW_WET - SOIL_RAW_DRY);
  return constrain(pct, 0.0f, 100.0f);
}

static void lcd_begin() {
  const int release[] = PINS_TO_RELEASE;
  for (int p : release) {
    pinMode(p, INPUT_PULLDOWN);
    delay(2);
    pinMode(p, INPUT);
  }
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, 100000);
  Wire.beginTransmission(LCD_I2C_ADDR);
  lcd_ok = Wire.endTransmission() == 0;
  if (!lcd_ok) {
    Serial.printf("[lcd] not found at 0x%02x, carrying on without it\n", LCD_I2C_ADDR);
    return;
  }
  lcd.init();
  lcd.backlight();
  lcd.print("Greenhouse hub");
}

// Line 1: Pot A moisture + light. Line 2: the on-device prediction for Pot A.
static void lcd_show(float moisture, float lux) {
  if (!lcd_ok) return;
  lcd.setCursor(0, 0);
  lcd.printf("S:%3d%% L:%4dlx  ", (int)moisture, (int)lux);
  lcd.setCursor(0, 1);
  if (pots[0].label >= 0)
    lcd.printf("%-11s %.2f", label_name(pots[0].label), pots[0].confidence);
  else
    lcd.print("predicting...   ");
}

void local_sensors_begin() {
  analogReadResolution(12);
  lcd_begin();
  Serial.printf("[local] soil on GPIO%d -> Pot A, light on GPIO%d, every %d s\n", PIN_SOIL,
                PIN_LIGHT, LOCAL_READ_INTERVAL_MS / 1000);
}

void local_sensors_loop() {
  if (last_read_ms && millis() - last_read_ms < LOCAL_READ_INTERVAL_MS) return;
  last_read_ms = millis();
  int soil_raw = read_avg(PIN_SOIL);
  int light_raw = read_avg(PIN_LIGHT);
  float moisture = soil_percent(soil_raw);
  float lux = light_raw * LIGHT_LUX_PER_COUNT;

  pot_add_reading(0, moisture, ++seq, FW_VERSION);   // Pot A = node 1
  climate.light = lux;
  mqtt_publish_light(lux);
  actuators_auto_light(lux);
  lcd_show(moisture, lux);
  Serial.printf("[local] soil raw %d -> %.1f %%, light raw %d -> %.0f lux\n", soil_raw, moisture,
                light_raw, lux);
}

#else
void local_sensors_begin() {}
void local_sensors_loop() {}
#endif
