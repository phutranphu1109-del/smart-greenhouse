# F02, F05 / T01 (simulated) – stand-in for the SHT30 + BH1750 on the relay board.
# Use this when the real board is wired up (pump/fan/light/mister all real, Tasmota flashed)
# but you don't have the SHT30 and BH1750 chips yet, so there's no real climate data for
# Tasmota's rules.txt (fan/light thresholds) to react to, and nothing for CoreIOT/the AI
# model to read either.
#
# It publishes fake tele/greenhouse/SENSOR readings (same JSON shape Tasmota would send),
# and since Tasmota can't run temp/lux rules without a real sensor, it also sends the
# fan/light relay commands itself so the board still behaves automatically. The pump and
# mister are untouched – command those for real from the gateway page / CoreIOT.
#
#   python tools/fake_climate_sensor.py                  # connects to localhost:1883
#   python tools/fake_climate_sensor.py --host 192.168.1.5
#   mosquitto_pub -t sim/greenhouse/heat -m on            # same hairdryer test as simulator.py
import argparse
import json
import math
import random
import sys
import time
from datetime import datetime

import paho.mqtt.client as mqtt

TOPIC = "greenhouse"  # must match gateway/config.yaml tasmota.topic and the real board's Topic


class FakeClimateSensor:
    def __init__(self, args):
        self.args = args
        self.heat = False
        self.relay_fan = False
        self.relay_light = False
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-fake-climate")
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def climate(self):
        # Same curve as tools/simulator.py, so dashboards/model see realistic numbers.
        now = datetime.now()
        hour = now.hour + now.minute / 60
        temp = 27 + 4 * math.sin((hour - 9) / 24 * 2 * math.pi)
        if self.heat:
            temp += 10
        if self.relay_fan:
            temp -= 3
        hum = 75 - 1.5 * (temp - 25)
        day = 6 <= hour <= 18
        daylight = max(0.0, math.sin((hour - 6) / 12 * math.pi)) * 900 if day else 0
        lux = daylight + (450 if self.relay_light else 0)
        return temp, min(max(hum, 20), 98), lux, day

    def apply_rules(self, temp, lux, day):
        # Mirrors firmware/relay_board_tasmota/rules.txt, since the real board can't run
        # its own rules without real sensor input.
        if temp > 32 and not self.relay_fan:
            self.set_relay(2, True)
        elif temp < 30 and self.relay_fan:
            self.set_relay(2, False)
        if day and lux < 200 and not self.relay_light:
            self.set_relay(3, True)
        elif (not day or lux > 700) and self.relay_light:
            self.set_relay(3, False)

    def set_relay(self, n, on):
        state = "ON" if on else "OFF"
        print(f"[fake-climate] -> relay {n} {state}")
        self.client.publish(f"cmnd/{self.args.topic}/Power{n}", state, qos=1)
        if n == 2:
            self.relay_fan = on
        elif n == 3:
            self.relay_light = on

    def on_connect(self, client, userdata, flags, reason_code, properties):
        print(f"fake climate sensor connected to {self.args.host}:{self.args.port}, "
              f"publishing tele/{self.args.topic}/SENSOR every {self.args.interval}s")
        client.subscribe(f"stat/{self.args.topic}/POWER#")
        client.subscribe("sim/greenhouse/heat")

    def on_message(self, client, userdata, msg):
        text = msg.payload.decode(errors="replace").strip().upper()
        if msg.topic == "sim/greenhouse/heat":
            self.heat = text.lower() == "on"
            print("[fake-climate] heat", self.heat)
        elif msg.topic.endswith("POWER2"):
            self.relay_fan = text == "ON"
        elif msg.topic.endswith("POWER3"):
            self.relay_light = text == "ON"

    def publish_sensor(self, temp, hum, lux):
        payload = {
            "Time": datetime.now().isoformat(timespec="seconds"),
            "SHT3X": {"Temperature": round(temp + random.gauss(0, 0.1), 1),
                      "Humidity": round(hum + random.gauss(0, 0.5), 1)},
            "BH1750": {"Illuminance": int(max(0, lux + random.gauss(0, 5)))},
            "TempUnit": "C",
        }
        self.client.publish(f"tele/{self.args.topic}/SENSOR", json.dumps(payload), qos=1)

    def run(self):
        self.client.connect(self.args.host, self.args.port)
        self.client.loop_start()
        while True:
            temp, hum, lux, day = self.climate()
            if self.args.rules:
                self.apply_rules(temp, lux, day)
            self.publish_sensor(temp, hum, lux)
            print(f"{datetime.now():%H:%M:%S} T={temp:.1f} H={hum:.0f} L={lux:.0f} "
                  f"fan={self.relay_fan} light={self.relay_light}")
            time.sleep(self.args.interval)


def main():
    ap = argparse.ArgumentParser(description="Fake SHT30 + BH1750 readings for a real relay board")
    ap.add_argument("--host", default="localhost", help="gateway's Mosquitto broker (use its LAN IP, not localhost, if run from another machine)")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--topic", default=TOPIC, help="must match the real board's Tasmota Topic")
    ap.add_argument("--interval", type=float, default=30, help="seconds between readings, matches Tasmota TelePeriod")
    ap.add_argument("--no-rules", dest="rules", action="store_false", help="don't drive fan/light, just publish readings")
    sys.stdout.reconfigure(line_buffering=True)
    FakeClimateSensor(ap.parse_args()).run()


if __name__ == "__main__":
    main()
