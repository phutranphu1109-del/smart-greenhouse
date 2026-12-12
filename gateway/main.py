# F04, F07, F09 / T08, T09, T10, T15 – gateway entry point.
# Local MQTT (hub + Tasmota) <-> CoreIOT gateway API, plus SQLite history, the trend forecast
# and the Flask page. Run from the repo root:  python -m gateway.main [--config gateway/config.yaml]
import argparse
import logging
import threading
import time

import yaml

from gateway.ai import forecast as fc
from gateway.bridge import tasmota_mapper as tm
from gateway.bridge.coreiot_gateway import CoreIotGateway
from gateway.bridge.local_mqtt import LocalMqtt
from gateway.storage.history import History
from gateway.web.app import create_app, run_in_thread

log = logging.getLogger("gateway")


class Greenhouse:
    """Latest state of every device plus the up/down message routing."""

    def __init__(self, cfg, history):
        self.cfg = cfg
        self.history = history
        self.names = cfg["child_devices"]          # key -> {"name", "type"}
        self.relays_cfg = cfg["tasmota"]["relays"]  # setPump -> 1 ...
        self.pump_max_s = cfg["tasmota"].get("pump_max_seconds", 10)
        # Latest values, shown on the gateway web page (T10).
        self.pots = {}        # "A" -> {"moisture", "prediction", ...}
        self.forecasts = {}   # "A" -> {"hours_to_water", "dry_rate_per_h"}
        self.climate = {}
        self.relays = {name: False for name in tm.RELAY_NAMES.values()}
        self.hub = {}
        self.tank_empty = False
        self.last_seen = {}   # device name -> unix time
        self.last_pump_on = 0.0
        self._pump_timer = None

        self.local = LocalMqtt(cfg["local_mqtt"]["host"], cfg["local_mqtt"]["port"], cfg["tasmota"]["topic"])
        types = {d["name"]: d["type"] for d in self.names.values()}
        c = cfg["coreiot"]
        self.cloud = CoreIotGateway(c["host"], c["port"], c["gateway_token"], types)

        self.local.on_pot = self.handle_pot
        self.local.on_hub = lambda v: self.forward("hub", v)
        self.local.on_climate = self.handle_climate
        self.local.on_relays = self.handle_relays
        self.local.on_alarm = self.handle_alarm
        self.local.on_command = lambda m, p: self.do_command(m, p, source="hub page")
        self.cloud.on_rpc = self.handle_rpc

    # --- up: local -> CoreIOT ---------------------------------------------
    def forward(self, key, values):
        device = self.names[key]["name"]
        self.last_seen[device] = time.time()
        if key == "hub":
            self.hub.update(values)
        self.cloud.send_telemetry(device, values)
        self.history.add(device, values)

    def handle_pot(self, pot, values):
        key = "pot_" + pot.lower()
        if key not in self.names:
            log.warning("unknown pot %s", pot)
            return
        old = self.pots.get(pot, {})
        if values.get("prediction") and values["prediction"] != old.get("prediction"):
            self.history.add_event("prediction", f"Pot {pot}: {old.get('prediction', '-')} -> {values['prediction']}")
        self.pots[pot] = {**old, **values}
        self.forward(key, values)
        self.check_events(pot)

    def handle_climate(self, values):
        self.climate.update(values)
        self.forward("climate", values)

    def handle_relays(self, states):
        changed = {k: v for k, v in states.items() if self.relays.get(k) != v}
        self.relays.update(states)
        # Attributes give the switch widgets their state. Telemetry only carries real changes, so
        # the "Watering history" table reads like a log (ON, OFF) instead of "false" every 30 s.
        self.cloud.send_attributes(self.names["relays"]["name"], states)
        self.last_seen[self.names["relays"]["name"]] = time.time()   # still "alive" between changes
        if changed:
            self.forward("relays", changed)
            log.info("relays changed %s", changed)
            if changed.get("pump"):
                self.last_pump_on = time.time()

    def handle_alarm(self, text):
        # Tasmota float-switch rule publishes tank_empty / tank_ok (F04 block, T13 alarm).
        self.tank_empty = text == "tank_empty"
        log.warning("tank alarm: %s", text)
        self.history.add_event("alarm", text)
        self.forward("relays", {"tank_empty": self.tank_empty})
        if self.tank_empty and self.relays.get("pump"):
            self.do_command("setPump", False, source="tank empty")

    # --- down: CoreIOT / web / hub page -> Tasmota ------------------------
    def do_command(self, method, params, source="rpc"):
        """Returns the RPC reply. Shared by CoreIOT RPC, the gateway page and the hub page."""
        relay = tm.get_method_relay(method, self.relays_cfg)
        if relay is not None:  # getPump etc: the switch widget asks for the current state
            return self.relays.get(tm.RELAY_NAMES[relay], False)

        cmd = tm.rpc_to_command(method, params, self.cfg["tasmota"]["topic"], self.relays_cfg)
        if cmd is None:
            return {"success": False, "error": f"unknown method {method}"}
        topic, payload = cmd
        if method == "setPump" and payload == "ON":
            if self.tank_empty:
                log.warning("pump blocked: tank empty (%s)", source)
                return {"success": False, "error": "tank_empty"}
            self._arm_pump_timer()
            self.last_pump_on = time.time()
            self.history.add_event("watering", source)
        log.info("%s: %s -> %s %s", source, method, topic, payload)
        self.local.publish(topic, payload)
        return {"success": True, "method": method, "state": payload == "ON"}

    def _arm_pump_timer(self):
        # Safety net: even if the "pump off" RPC never arrives (internet drop),
        # the pump stops after pump_max_seconds so the box doesn't flood.
        if self._pump_timer:
            self._pump_timer.cancel()
        self._pump_timer = threading.Timer(self.pump_max_s, self.do_command, ("setPump", False, "pump timeout"))
        self._pump_timer.daemon = True
        self._pump_timer.start()

    def handle_rpc(self, device, request_id, method, params):
        result = self.do_command(method, params, source=f"CoreIOT {device}")
        self.cloud.reply_rpc(device, request_id, result)

    # --- T09: AI on the gateway ---------------------------------------------
    def check_events(self, pot):
        """Run the event rules on the two newest readings (every pot message)."""
        device = self.names["pot_" + pot.lower()]["name"]
        points = self.history.series(device, "moisture", 1)[-2:]
        pump_recent = time.time() - self.last_pump_on < 600
        for event in fc.detect_events(points, pump_recent):
            log.warning("event %s on %s", event, device)
            self.history.add_event(event, device)
            self.cloud.send_telemetry(device, {"event": event})

    def run_forecast(self):
        """F09: every N minutes, fit the last 6 h and send hours_to_water to CoreIOT."""
        f = self.cfg["forecast"]
        for pot in ("A", "B"):
            device = self.names["pot_" + pot.lower()]["name"]
            points = self.history.series(device, "moisture", f["window_hours"])
            hours, slope = fc.forecast_hours(points, f["threshold_percent"])
            self.forecasts[pot] = {"hours_to_water": hours, "dry_rate_per_h": slope}
            values = {"forecast_status": "ok" if hours is not None else "no_trend"}
            if hours is not None:   # ThingsBoard rejects null values, so only send real numbers
                values["hours_to_water"] = round(hours, 2)
            if slope is not None:
                values["dry_rate_per_h"] = round(-slope, 3)
            log.info("forecast %s: %s", device, values)
            self.cloud.send_telemetry(device, values)
            if hours is not None and hours < 3:
                self.history.add_event("forecast", f"{device} needs water in ~{hours:.1f} h")

    def forecast_loop(self):
        interval = self.cfg["forecast"]["interval_minutes"] * 60
        while True:
            time.sleep(interval)
            try:
                self.run_forecast()
                self.history.prune()
            except Exception:
                log.exception("forecast failed")

    def start(self):
        self.local.start()
        self.cloud.start()
        threading.Thread(target=self.forecast_loop, daemon=True).start()

    def stop(self):
        self.local.stop()
        self.cloud.stop()


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Smart Greenhouse IoT gateway")
    parser.add_argument("--config", default="gateway/config.yaml")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)-8s %(levelname)-7s %(message)s")

    cfg = load_config(args.config)
    history = History(cfg["history"]["db_path"])
    gh = Greenhouse(cfg, history)
    gh.start()
    web = cfg["web"]
    run_in_thread(create_app(gh, history), web["host"], web["port"])
    log.info("gateway running, page on http://localhost:%s  (Ctrl+C to stop)", web["port"])
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        gh.stop()


if __name__ == "__main__":
    main()
