// F04 / T01, T07 – actuators wired straight to the hub board (Yolo:Bit kit).
// The real fan stands in for Tasmota relay 2 and the RGB LED module (glowing purple) for the
// grow light on relay 3. The hub obeys the same cmnd/greenhouse/PowerN command and answers with
// stat/greenhouse/POWERn, exactly like Tasmota, so the gateway, CoreIOT dashboard switches and
// rules work unchanged.
#include "hub.h"

#if USE_LOCAL_ACTUATORS
#include <Adafruit_NeoPixel.h>
#include "board_pins.h"

static bool fan_on = false, light_on = false;
static Adafruit_NeoPixel grow_led(GROW_LED_COUNT, PIN_GROW_LED, NEO_GRB + NEO_KHZ800);

static void set_fan(bool on) {
  fan_on = on;
  digitalWrite(PIN_FAN, on ? HIGH : LOW);
  Serial.printf("[fan] %s\n", on ? "ON" : "OFF");
}

// Red + blue (purple): the colours plants absorb most, like a real grow light.
static void set_light(bool on) {
  light_on = on;
  uint32_t c = on ? grow_led.Color(255, 0, 180) : 0;
  for (int i = 0; i < GROW_LED_COUNT; i++) grow_led.setPixelColor(i, c);
  grow_led.show();
  Serial.printf("[grow light] %s\n", on ? "ON" : "OFF");
}

void actuators_begin() {
  pinMode(PIN_FAN, OUTPUT);
  grow_led.begin();
  set_fan(false);     // like Tasmota PowerOnState 0: everything off after a reboot
  set_light(false);
}

static bool parse_on_off(const String& payload, bool current) {
  String p = payload;
  p.toUpperCase();
  if (p == "ON" || p == "1" || p == "TRUE") return true;
  if (p == "OFF" || p == "0" || p == "FALSE") return false;
  if (p == "TOGGLE") return !current;
  return current;   // "" or "STATE" = just report
}

// Called by mqtt_link.cpp for cmnd/<topic>/PowerN. Returns true if this board owns relay n.
bool actuators_command(int relay, const String& payload) {
  if (relay == FAN_RELAY) {
    set_fan(parse_on_off(payload, fan_on));
    mqtt_publish_relay(FAN_RELAY, fan_on);
    return true;
  }
  if (relay == LIGHT_RELAY) {
    set_light(parse_on_off(payload, light_on));
    mqtt_publish_relay(LIGHT_RELAY, light_on);
    return true;
  }
  return false;
}

// Same rule as rules.txt on the Tasmota board, but run here with the real light sensor so it
// also works when the laptop or Wi-Fi is down. Called after every light reading (10 s).
// 200/700 lux hysteresis: the LEDs' own glow must not switch them straight back off.
void actuators_auto_light(float lux) {
#if AUTO_LIGHT
  struct tm now;
  bool day = true;   // no NTP time yet: assume day rather than leave the plants dark
  if (getLocalTime(&now, 0)) day = now.tm_hour >= DAY_START_HOUR && now.tm_hour < DAY_END_HOUR;
  bool want = light_on;
  if (day && lux < AUTO_LIGHT_ON_LUX) want = true;
  else if (!day || lux > AUTO_LIGHT_OFF_LUX) want = false;
  if (want != light_on) {
    Serial.printf("[rule] light %.0f lux, %s -> grow light %s\n", lux, day ? "day" : "night",
                  want ? "ON" : "OFF");
    set_light(want);
    mqtt_publish_relay(LIGHT_RELAY, light_on);
  }
#endif
}

// After (re)connecting, tell the gateway both start off.
void actuators_report() {
  mqtt_publish_relay(FAN_RELAY, fan_on);
  mqtt_publish_relay(LIGHT_RELAY, light_on);
}

#else
void actuators_begin() {}
bool actuators_command(int, const String&) { return false; }
void actuators_report() {}
void actuators_auto_light(float) {}
#endif
