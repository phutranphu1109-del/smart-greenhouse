# F07 / T08 – the local side of the gateway: Mosquitto with the hub and the Tasmota board.
# Topics (the same ones the simulator and the real devices use, see docs/progress/phase2_*.md):
#   greenhouse/hub/pot/A, /B   hub -> {"moisture", "prediction", "confidence", "seq", "fw_version"}
#   greenhouse/hub/status      hub -> {"fw_version", "uptime_s", "rssi", "inference_us"}
#   greenhouse/hub/cmd         hub page button -> {"method": "setPump", "params": true}
#   greenhouse/alarm           Tasmota rule -> "tank_empty" / "tank_ok"
#   greenhouse/climate/temperature  Tasmota rule, at once when > 35 °C -> "36.2" (fast alert, F05)
#   tele/greenhouse/SENSOR     Tasmota SHT3X + BH1750 every TelePeriod
#   tele/greenhouse/STATE      Tasmota relay states every TelePeriod
#   stat/greenhouse/POWERn     Tasmota answer after a relay command
import json
import logging

import paho.mqtt.client as mqtt

from gateway.bridge import tasmota_mapper as tm

log = logging.getLogger("local")


class LocalMqtt:
    def __init__(self, host, port, tasmota_topic):
        self.topic = tasmota_topic
        # Callbacks, set by main.py. Each gets already-parsed values.
        self.on_pot = None       # fn(pot_letter, values_dict)
        self.on_hub = None       # fn(values_dict)
        self.on_climate = None   # fn(values_dict)
        self.on_relays = None    # fn(states_dict)
        self.on_alarm = None     # fn(text)
        self.on_command = None   # fn(method, params)  from the hub page
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-gateway-local")
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(min_delay=1, max_delay=10)
        self.host, self.port = host, port

    def start(self):
        self.client.connect_async(self.host, self.port, keepalive=30)
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def publish(self, topic, payload):
        self.client.publish(topic, payload, qos=1)

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        log.info("connected to local broker %s:%s", self.host, self.port)
        client.subscribe([("greenhouse/#", 1), (f"tele/{self.topic}/#", 0), (f"stat/{self.topic}/#", 1)])
        # Ask Tasmota for its relay states once, so the gateway starts with real values.
        client.publish(f"cmnd/{self.topic}/State", "")

    def _on_message(self, client, userdata, msg):
        topic, text = msg.topic, msg.payload.decode(errors="replace")
        try:
            self._route(topic, text)
        except Exception:  # one bad message must not kill the MQTT thread
            log.exception("failed to handle %s %s", topic, text)

    def _route(self, topic, text):
        if topic.startswith("greenhouse/hub/pot/"):
            pot = topic.rsplit("/", 1)[1].upper()
            if self.on_pot:
                self.on_pot(pot, json.loads(text))
        elif topic == "greenhouse/hub/status":
            if self.on_hub:
                self.on_hub(json.loads(text))
        elif topic == "greenhouse/hub/cmd":
            cmd = json.loads(text)
            if self.on_command:
                self.on_command(cmd.get("method"), cmd.get("params"))
        elif topic == "greenhouse/alarm":
            if self.on_alarm:
                self.on_alarm(text.strip())
        elif topic == "greenhouse/climate/temperature":
            # Sent by Rule1 the moment it gets > 35 °C, so CoreIOT can alarm within 10 s
            # instead of waiting up to 30 s for the next tele/SENSOR.
            if self.on_climate:
                self.on_climate({"temperature": float(text)})
        elif topic == f"tele/{self.topic}/SENSOR":
            values = tm.parse_sensor(text)
            if values and self.on_climate:
                self.on_climate(values)
        elif topic in (f"tele/{self.topic}/STATE", f"stat/{self.topic}/RESULT"):
            states = tm.parse_state(text)
            if states and self.on_relays:
                self.on_relays(states)
        elif topic.startswith(f"stat/{self.topic}/POWER"):
            states = tm.parse_power_topic(topic, text, self.topic)
            if states and self.on_relays:
                self.on_relays(states)
