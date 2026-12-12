# F01, F02, F03, F05, F06 / T06, T01, T04 (simulated) – fake greenhouse for testing without hardware.
# Pretends to be: the hub (which forwards the two soil nodes + prediction) and the Tasmota relay board.
# It publishes the same MQTT topics as the real devices and answers relay commands like Tasmota.
#
#   python tools/simulator.py                     # 1 real second = 1 simulated minute
#   python tools/simulator.py --speed 1           # real time
#   mosquitto_pub -t sim/greenhouse/heat -m on    # hairdryer: +10 °C (test fan rule + alarm)
#   mosquitto_pub -t sim/greenhouse/tank -m empty # float switch: tank empty alarm
#   mosquitto_pub -t sim/greenhouse/dry -m A      # pull pot A's sensor out (moisture drops fast)
#   python tools/simulator.py --real-hub --speed 1  # Yolo:Bit plugged in: fake only Pot B + temp/humidity + relays
#   python tools/simulator.py --real-hub --real-pot-b --speed 1  # + real soil node: fake only temp/humidity + relays
import argparse
import json
import math
import random
import sys
import time
from collections import deque
from datetime import datetime, timedelta

import paho.mqtt.client as mqtt

TOPIC = "greenhouse"  # Tasmota topic, same as the real board
LABELS = ["ok", "water_soon", "water_now", "overwatered"]


class Pot:
    def __init__(self, letter, node, moisture, base_rate):
        self.letter, self.node = letter, node
        self.moisture = moisture
        self.base_rate = base_rate          # % lost per hour at 25 °C, 60 % RH, dark
        self.seq = 0
        self.history = deque(maxlen=200)    # (sim_time, moisture) for the 30-min slope
        self.fast_dry = False

    def step(self, hours, temp, hum, lux):
        # Warmer, drier and brighter air dries the soil faster (that's what the model learns).
        rate = self.base_rate * (1 + 0.06 * (temp - 25)) * (1 + 0.015 * (60 - hum)) * (1 + lux / 1500)
        if self.fast_dry:
            rate *= 40
        self.moisture -= max(rate, 0.05) * hours
        self.moisture = min(max(self.moisture, 5.0), 95.0)

    def reading(self):
        return round(self.moisture + random.gauss(0, 0.4), 1)  # ADC noise


class Simulator:
    def __init__(self, args):
        self.args = args
        self.sim_time = datetime.now()
        self.pots = [Pot("A", 1, 62.0, 1.2), Pot("B", 2, 48.0, 1.8)]
        self.relays = {1: False, 2: False, 3: False, 4: False}  # pump, fan, light, mister
        self.real_relays = {int(n) for n in args.real_relays.split(",") if n.strip()}
        self.heat = False
        self.hot_sent = False
        self.tank_ml = 2000.0
        self.tank_alarm = False
        self.start = time.time()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-simulator")
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    # --- environment -------------------------------------------------------
    def climate(self):
        hour = self.sim_time.hour + self.sim_time.minute / 60
        temp = 27 + 4 * math.sin((hour - 9) / 24 * 2 * math.pi)   # peak around 15:00
        if self.heat:
            temp += 10
        if self.relays[2]:
            temp -= 3                                                # fan
        hum = 75 - 1.5 * (temp - 25) + (12 if self.relays[4] else 0)  # mister
        daylight = max(0.0, math.sin((hour - 6) / 12 * math.pi)) * 900 if 6 <= hour <= 18 else 0
        lux = daylight + (450 if self.relays[3] else 0)              # grow light
        return temp, min(max(hum, 20), 98), lux

    def tasmota_rules(self, temp, lux):
        # Same logic as firmware/relay_board_tasmota/rules.txt, so the demo behaves the same offline.
        hot = temp > 35                       # Rule1 fast alert: publish once when crossing 35 °C
        if hot and not self.hot_sent:
            self.publish("greenhouse/climate/temperature", f"{temp:.1f}")
        self.hot_sent = hot
        if temp > 32 and not self.relays[2]:
            self.set_relay(2, True)
        elif temp < 30 and self.relays[2]:
            self.set_relay(2, False)
        day = 6 <= self.sim_time.hour < 18
        if day and lux < 200 and not self.relays[3]:
            self.set_relay(3, True)
        elif (not day or lux > 700) and self.relays[3]:
            self.set_relay(3, False)

    # --- the hub's job: prediction -----------------------------------------
    def predict(self, pot):
        """Stand-in for the TinyML model, so the gateway/RuleChain see realistic classes."""
        m = pot.moisture
        old = [v for t, v in pot.history if self.sim_time - t <= timedelta(minutes=30)]
        slope = (old[0] - m) / 0.5 if len(old) > 1 else 0  # % lost per hour
        if m > 85:
            label = "overwatered"
        elif m < 30:
            label = "water_now"
        elif slope > 0 and (m - 30) / slope < 3:
            label = "water_soon"
        else:
            label = "ok"
        return label, round(random.uniform(0.80, 0.99), 2)

    # --- MQTT ----------------------------------------------------------------
    def on_connect(self, client, userdata, flags, reason_code, properties):
        print(f"simulator connected to {self.args.host}:{self.args.port}, speed x{self.args.speed}")
        client.subscribe([(f"cmnd/{TOPIC}/#", 1), ("sim/greenhouse/#", 1), (f"stat/{TOPIC}/#", 1)])
        self.publish_state()

    def on_message(self, client, userdata, msg):
        topic, text = msg.topic, msg.payload.decode().strip()
        if topic.startswith(f"stat/{TOPIC}/POWER"):
            n = topic[len(f"stat/{TOPIC}/POWER"):]
            if n.isdigit() and int(n) in self.real_relays:   # follow the real board's state
                self.relays[int(n)] = text.upper() == "ON"
        elif topic.startswith(f"cmnd/{TOPIC}/"):
            cmd = topic.rsplit("/", 1)[1].lower()
            if cmd.startswith("power") and cmd[5:].isdigit() and int(cmd[5:]) in self.real_relays:
                pass  # a real board (the Yolo:Bit) answers this relay
            elif cmd.startswith("power") and cmd[5:].isdigit() and int(cmd[5:]) in self.relays:
                n = int(cmd[5:])
                up = text.upper()
                if up in ("", "STATE"):
                    pass  # query only
                elif up == "TOGGLE":
                    self.set_relay(n, not self.relays[n])
                else:
                    self.set_relay(n, up in ("ON", "1", "TRUE"))
                self.publish(f"stat/{TOPIC}/POWER{n}", "ON" if self.relays[n] else "OFF")
            elif cmd == "state":
                self.publish_state()
        elif topic == "sim/greenhouse/heat":
            self.heat = text.lower() == "on"
            print("heat", self.heat)
        elif topic == "sim/greenhouse/tank":
            self.tank_ml = 2000.0 if text.lower() in ("full", "ok", "refill") else 0.0
            self.check_tank()
        elif topic == "sim/greenhouse/dry":
            for p in self.pots:
                p.fast_dry = p.letter == text.upper()
        elif topic == "sim/greenhouse/wet":
            for p in self.pots:
                if p.letter == text.upper():
                    p.moisture, p.fast_dry = 70.0, False

    def set_relay(self, n, on):
        if self.relays[n] == on:
            return
        if n in self.real_relays:
            # Real hardware: send the command like a Tasmota rule would; the state comes back
            # on stat/.../POWERn from the board.
            self.publish(f"cmnd/{TOPIC}/Power{n}", "ON" if on else "OFF")
            return
        self.relays[n] = on
        state = "ON" if on else "OFF"
        print(f"relay {n} -> {state}")
        self.publish(f"stat/{TOPIC}/RESULT", json.dumps({f"POWER{n}": state}))
        self.publish(f"stat/{TOPIC}/POWER{n}", state)

    def publish(self, topic, payload):
        self.client.publish(topic, payload, qos=1)

    def publish_state(self):
        state = {"Time": self.sim_time.isoformat(timespec="seconds"),
                 **{f"POWER{n}": "ON" if v else "OFF" for n, v in self.relays.items()}}
        self.publish(f"tele/{TOPIC}/STATE", json.dumps(state))

    def check_tank(self):
        empty = self.tank_ml < 100
        if empty != self.tank_alarm:
            self.tank_alarm = empty
            self.publish("greenhouse/alarm", "tank_empty" if empty else "tank_ok")
            print("tank", "EMPTY" if empty else "ok")

    # --- main loop -------------------------------------------------------------
    def run(self):
        self.client.connect(self.args.host, self.args.port)
        self.client.loop_start()
        last = time.time()
        next_pot = next_tele = next_status = 0.0
        while True:
            now = time.time()
            dt = now - last
            last = now
            self.sim_time += timedelta(seconds=dt * self.args.speed)
            temp, hum, lux = self.climate()

            for p in self.pots:
                p.step(dt * self.args.speed / 3600, temp, hum, lux)
                if self.relays[1]:              # pump: real seconds, it's on for ~5 s
                    p.moisture = min(95.0, p.moisture + 3.0 * dt)  # 5 s run ≈ +15 %
                p.history.append((self.sim_time, p.moisture))
            if self.relays[1]:
                self.tank_ml -= 20 * dt         # ~20 ml/s mini pump
                self.check_tank()
            if self.args.rules:
                self.tasmota_rules(temp, lux)

            if now >= next_pot:                 # hub forwards each soil node (F01) + prediction (F03)
                next_pot = now + self.args.pot_interval
                for p in self.pots:
                    if self.args.real_hub and p.letter == "A":
                        continue                # the real Yolo:Bit sends Pot A itself
                    if self.args.real_pot_b and p.letter == "B":
                        continue                # a real soil node sends Pot B over ESP-NOW
                    p.seq += 1
                    if random.random() < self.args.loss:
                        continue                # simulated ESP-NOW packet loss
                    label, conf = self.predict(p)
                    msg = {"node": p.node, "moisture": p.reading(), "prediction": label,
                           "confidence": conf, "seq": p.seq, "fw_version": 100,
                           "sent_ms": int(now * 1000)}
                    self.publish(f"greenhouse/hub/pot/{p.letter}", json.dumps(msg))
            if now >= next_tele:                # Tasmota TelePeriod (F02)
                next_tele = now + self.args.tele_interval
                sensor = {"Time": self.sim_time.isoformat(timespec="seconds"),
                          "SHT3X": {"Temperature": round(temp + random.gauss(0, 0.1), 1),
                                    "Humidity": round(hum + random.gauss(0, 0.5), 1)},
                          "TempUnit": "C"}
                if not self.args.real_hub:      # the real Yolo:Bit has its own light sensor
                    sensor["BH1750"] = {"Illuminance": int(max(0, lux + random.gauss(0, 5)))}
                self.publish(f"tele/{TOPIC}/SENSOR", json.dumps(sensor))
                self.publish_state()
                print(f"{self.sim_time:%H:%M} T={temp:.1f} H={hum:.0f} L={lux:.0f} "
                      f"A={self.pots[0].moisture:.1f} B={self.pots[1].moisture:.1f} relays={self.relays}")
            if now >= next_status and not self.args.real_hub:
                next_status = now + 60
                self.publish("greenhouse/hub/status", json.dumps(
                    {"fw_version": 100, "uptime_s": int(now - self.start),
                     "rssi": random.randint(-65, -50), "inference_us": random.randint(700, 950)}))
            time.sleep(0.2)


def main():
    ap = argparse.ArgumentParser(description="Fake soil nodes + hub + Tasmota over MQTT")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--speed", type=float, default=60, help="simulated seconds per real second")
    ap.add_argument("--pot-interval", type=float, default=10, help="real s between hub pot messages")
    ap.add_argument("--tele-interval", type=float, default=30, help="real s between Tasmota SENSOR")
    ap.add_argument("--loss", type=float, default=0.01, help="fake ESP-NOW packet loss (0-1)")
    ap.add_argument("--no-rules", dest="rules", action="store_false", help="disable fake Tasmota rules")
    ap.add_argument("--real-pot-b", action="store_true",
                    help="a real soil node (NODE_ID 2) is online: don't fake Pot B")
    ap.add_argument("--real-hub", action="store_true",
                    help="the Yolo:Bit is online: don't fake Pot A, the hub status or the light sensor")
    ap.add_argument("--real-relays", default="",
                    help="relay numbers wired to real hardware, e.g. 2 = the fan on the Yolo:Bit")
    sys.stdout.reconfigure(line_buffering=True)  # show prints right away, even when piped to a log
    Simulator(ap.parse_args()).run()


if __name__ == "__main__":
    main()
