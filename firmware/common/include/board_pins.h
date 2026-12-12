// F01, F02 / T06 – every board pin lives here, nowhere else. The board is picked with
// -D BOARD_YOLO_BIT or -D BOARD_YOLO_UNO in platformio.ini.
#pragma once

#if defined(BOARD_YOLO_BIT)
// Yolo:Bit v5 revB (ESP32-S3-WROOM-1) in the OhStem expansion board. OhStem only publishes the
// old classic-ESP32 Yolo:Bit map, so these were measured with tools/pin_finder (2026-11-16).
// Never use GPIO19/20 (USB) or 26-37 (flash + PSRAM).
#define PIN_SOIL 2       // soil probe port: dry 0 .. wet ~1000+ (raw ADC)
#define PIN_LIGHT 1      // light sensor port: covered ~0 .. room light ~3700 (raw ADC)
#define PIN_I2C_SDA 11   // P20 – LCD1602 at 0x21, accelerometer at 0x19
#define PIN_I2C_SCL 12   // P19
#define PIN_FAN 4        // OhStem mini fan in the third side port (found with tools/output_finder)
#define PIN_GROW_LED 45  // WS2812 RGB LEDs used as the grow light (found with tools/output_finder)
// At power-on one of these holds the I2C bus low; setting them all to plain inputs frees it.
// Which one exactly: TODO(verify on hardware).
#define PINS_TO_RELEASE {0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, \
                         21, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48}

#elif defined(BOARD_YOLO_UNO)
#define PIN_SOIL -1      // TODO(verify on hardware) – no YoloUNO in hand yet
#define PIN_LIGHT -1     // TODO(verify on hardware)
#define PIN_I2C_SDA -1   // TODO(verify on hardware)
#define PIN_I2C_SCL -1   // TODO(verify on hardware)
#define PIN_FAN -1       // TODO(verify on hardware)
#define PIN_GROW_LED -1  // TODO(verify on hardware)
#define PINS_TO_RELEASE {}

#else
#error "Define BOARD_YOLO_BIT or BOARD_YOLO_UNO in platformio.ini build_flags"
#endif
