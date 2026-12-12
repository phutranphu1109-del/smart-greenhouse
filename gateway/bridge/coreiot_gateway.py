# F07 / T15, F04 / T08 – talk to CoreIOT with the ThingsBoard *gateway* MQTT API.
# One MQTT connection (the gateway device token) carries data for all child devices.
#   v1/gateway/connect     announce a child device -> CoreIOT creates it if it doesn't exist
#   v1/gateway/telemetry   {"Pot A": [{"ts": ms, "values": {...}}]}
#   v1/gateway/attributes  {"Relays": {"pump": true}}
#   v1/gateway/rpc         commands down, replies up
import json
import logging
import time

import paho.mqtt.client as mqtt

log = logging.getLogger("coreiot")


class CoreIotGateway:
    def __init__(self, host, port, token, device_types):
        """device_types maps child device name -> device profile (type), e.g. {"Pot A": "Pot"}."""
        self.device_types = device_types
        self.connected = False
        self.on_rpc = None  # set by main.py: fn(device, request_id, method, params)
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-gateway")
        self.client.username_pw_set(token)  # ThingsBoard: token as username, no password
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        # Keep messages while CoreIOT is unreachable and send them after reconnect.
        self.client.max_queued_messages_set(5000)
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)
        self.host, self.port = host, port

    def start(self):
        # connect_async + loop_start: don't crash if the internet is down at boot,
        # paho keeps retrying in the background (the local side keeps working).
        self.client.connect_async(self.host, self.port, keepalive=60)
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    # --- callbacks ---------------------------------------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            log.error("CoreIOT refused connection: %s (check gateway_token)", reason_code)
            return
        self.connected = True
        log.info("connected to CoreIOT %s", self.host)
        client.subscribe("v1/gateway/rpc", qos=1)
        # Re-announce children after every reconnect so they show as active.
        for name, dtype in self.device_types.items():
            self._publish("v1/gateway/connect", {"device": name, "type": dtype})

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected = False
        log.warning("disconnected from CoreIOT (%s), will retry", reason_code)

    def _on_message(self, client, userdata, msg):
        # {"device": "Relays", "data": {"id": 3, "method": "setPump", "params": true}}
        try:
            req = json.loads(msg.payload)
            device, data = req["device"], req["data"]
        except (ValueError, KeyError, TypeError) as e:
            log.warning("bad RPC message %s: %s", msg.payload, e)
            return
        # Our own replies use the same topic ({"device", "id", "data"}); some brokers echo
        # them back to us. A request has the id *inside* data, so skip anything else.
        if "id" in req or not isinstance(data, dict) or "method" not in data:
            return
        log.info("RPC <- %s %s(%s)", device, data["method"], data.get("params"))
        if self.on_rpc:
            try:
                self.on_rpc(device, data.get("id"), data["method"], data.get("params"))
            except Exception:  # never let one bad command kill the MQTT thread
                log.exception("RPC handler failed")

    # --- sending -----------------------------------------------------------
    def _publish(self, topic, obj):
        self.client.publish(topic, json.dumps(obj), qos=1)

    def send_telemetry(self, device, values, ts_ms=None):
        ts_ms = ts_ms or int(time.time() * 1000)
        self._publish("v1/gateway/telemetry", {device: [{"ts": ts_ms, "values": values}]})

    def send_attributes(self, device, attrs):
        self._publish("v1/gateway/attributes", {device: attrs})

    def reply_rpc(self, device, request_id, result):
        self._publish("v1/gateway/rpc", {"device": device, "id": request_id, "data": result})
