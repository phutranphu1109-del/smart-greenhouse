// F01, F02 / T06 (bring-up) – read the light + soil sensors and show them on the LCD.
// Pins were measured with tools/pin_finder on 2026-11-16 (no published Yolo:Bit S3 map exists).
#include <Arduino.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

const int LIGHT_PIN = 1;   // measured: bright ~3500, covered ~0
const int SOIL_PIN = 2;    // measured: dry 0, gripped ~1000
const int I2C_SDA = 11;    // measured
const int SCL_CANDIDATES[] = {12, 14};  // the pin finder couldn't tell these apart
const uint8_t LCD_ADDR = 0x21;          // measured

LiquidCrystal_I2C lcd(LCD_ADDR, 16, 2);
bool lcdOk = false;

void setup() {
  Serial.begin(115200);
  delay(2000);
  Serial.println("\nYolo:Bit bring-up: light + soil + LCD");

  // Some pin's power-on state holds the I2C bus low (which one is still TODO(verify on hardware)).
  // Setting every free pin to a plain input first frees the bus, as found with tools/pin_finder.
  const int freePins[] = {0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
                          21, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48};
  for (int p : freePins) { pinMode(p, INPUT_PULLDOWN); delay(2); pinMode(p, INPUT); }

  // Try each SCL candidate and keep the one where the LCD answers.
  for (int scl : SCL_CANDIDATES) {
    Wire.begin(I2C_SDA, scl, 100000);
    Wire.beginTransmission(LCD_ADDR);
    if (Wire.endTransmission() == 0) {
      Serial.printf("LCD found: SDA=GPIO%d SCL=GPIO%d\n", I2C_SDA, scl);
      lcdOk = true;
      break;
    }
    Wire.end();
  }
  if (!lcdOk) Serial.println("LCD not found on any SCL candidate");

  if (lcdOk) {
    lcd.init();
    lcd.backlight();
    lcd.print("Greenhouse test");
  }
  analogReadResolution(12);
}

void loop() {
  int light = analogRead(LIGHT_PIN);
  int soil = analogRead(SOIL_PIN);
  // Raw 0-4095 for now; real % calibration comes in the hub firmware (F01).
  Serial.printf("light=%4d  soil=%4d\n", light, soil);
  if (lcdOk) {
    lcd.setCursor(0, 0);
    lcd.printf("Light: %4d    ", light);
    lcd.setCursor(0, 1);
    lcd.printf("Soil:  %4d    ", soil);
  }
  delay(1000);
}
