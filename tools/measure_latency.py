# F07, F05 / T08, T11, T13, T15 – Ch. 4 latency measurements, printing mean / min / max.
#
#   python tools/measure_latency.py local-rpc   # gateway page button -> relay (no internet needed)
#   python tools/measure_latency.py rpc         # CoreIOT RPC (= dashboard switch) -> relay
#   python tools/measure_latency.py sensor      # hub publishes a pot reading -> visible on CoreIOT
#   python tools/measure_latency.py alarm       # > 35 °C message -> CoreIOT alarm created
#
# "relay" = the moment Tasmota (or the simulator) answers stat/greenhouse/POWERn on local MQTT.
# The cloud modes log in to CoreIOT's REST API with COREIOT_URL / USER / PASSWORD from .env.
# Clock note: "sensor" and "alarm" compare this PC's clock with CoreIOT's – keep NTP on.
import argparse
import json
import os
import statistics
import threading
import time
import urllib.parse
import urllib.request

import paho.mqtt.client as mqtt


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k, v)


def report(name, values_ms, target=None):
    if not values_ms:
        print(f"{name}: no samples")
        return
    t = f"  (target < {target} ms)" if target else ""
    print(f"\n=== {name}: n={len(values_ms)}  mean {statistics.mean(values_ms):.0f} ms  "
          f"min {min(values_ms):.0f} ms  max {max(values_ms):.0f} ms{t}")


# --- local MQTT: watch relay answers ---------------------------------------------------------
class RelayWatcher:
    def __init__(self, host, port):
        self.events = {}          # relay number -> (time, "ON"/"OFF")
        self.cond = threading.Condition()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="latency-watch")
        self.c.on_message = self.on_message
        self.c.connect(host, port)
        self.c.subscribe("stat/greenhouse/+")
        self.c.loop_start()

    def on_message(self, client, userdata, msg):
        if msg.topic[-1].isdigit() and "POWER" in msg.topic:
            with self.cond:
                self.events[int(msg.topic[-1])] = (time.time(), msg.payload.decode())
                self.cond.notify_all()

    def wait_for(self, relay, state, since, timeout=10):
        with self.cond:
            ok = self.cond.wait_for(lambda: relay in self.events and self.events[relay][0] >= since
                                    and self.events[relay][1] == state, timeout)
            return self.events[relay][0] if ok else None


# --- CoreIOT REST ---------------------------------------------------------------------------
class CoreIot:
    def __init__(self):
        load_env()
        self.url = os.environ.get("COREIOT_URL", "").rstrip("/")
        if not self.url or "example" in self.url:
            raise SystemExit("set COREIOT_URL, COREIOT_USER, COREIOT_PASSWORD in .env")
        body = {"username": os.environ["COREIOT_USER"], "password": os.environ["COREIOT_PASSWORD"]}
        self.token = self.call("POST", "/api/auth/login", body, auth=False)["token"]

    def call(self, method, path, body=None, auth=True):
        req = urllib.request.Request(self.url + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None)
        req.add_header("Content-Type", "application/json")
        if auth:
            req.add_header("X-Authorization", "Bearer " + self.token)
        with urllib.request.urlopen(req, timeout=15) as r:
            text = r.read()
            return json.loads(text) if text else {}

    def device_id(self, name):
        q = urllib.parse.quote(name)
        return self.call("GET", f"/api/tenant/devices?deviceName={q}")["id"]["id"]


# --- modes ----------------------------------------------------------------------------------
def toggle_test(send, watcher, runs, relay=2, method="setFan"):
    """send(method, on) issues the command; measure until Tasmota reports the relay state."""
    results, state = [], False
    for i in range(runs):
        state = not state
        t0 = time.time()
        send(method, state)
        t1 = watcher.wait_for(relay, "ON" if state else "OFF", t0)
        if t1:
            results.append((t1 - t0) * 1000)
            print(f"  run {i + 1}: {results[-1]:.0f} ms", flush=True)
        else:
            print(f"  run {i + 1}: timeout")
        time.sleep(1.5)
    send(method, False)
    return results


def mode_local_rpc(args):
    w = RelayWatcher(args.host, args.port)

    def send(method, on):
        name = {"setFan": "fan"}[method]
        req = urllib.request.Request(f"{args.gateway}/api/relay/{name}", method="POST",
                                     data=json.dumps({"on": on}).encode(),
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10).read()

    report("gateway page button -> relay", toggle_test(send, w, args.runs), 2000)


def mode_rpc(args):
    w, cloud = RelayWatcher(args.host, args.port), CoreIot()
    dev = cloud.device_id("Relays")

    def send(method, on):   # same REST call the dashboard switch makes
        cloud.call("POST", f"/api/plugins/rpc/twoway/{dev}", {"method": method, "params": on, "timeout": 5000})

    report("CoreIOT RPC (dashboard switch) -> relay", toggle_test(send, w, args.runs), 2000)


def mode_sensor(args):
    """Note the local arrival time of each pot message (by seq), then poll CoreIOT for that seq."""
    cloud = CoreIot()
    dev = cloud.device_id("Pot A")
    seen = {}

    def on_message(client, userdata, msg):
        seen[json.loads(msg.payload)["seq"]] = time.time()

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="latency-sensor")
    c.on_message = on_message
    c.connect(args.host, args.port)
    c.subscribe("greenhouse/hub/pot/A")
    c.loop_start()
    results, done = [], set()
    print(f"waiting for {args.runs} readings of Pot A…")
    while len(results) < args.runs:
        latest = cloud.call("GET", f"/api/plugins/telemetry/DEVICE/{dev}/values/timeseries?keys=seq")
        if latest.get("seq"):
            seq = int(float(latest["seq"][0]["value"]))
            if seq in seen and seq not in done:
                done.add(seq)
                results.append((time.time() - seen[seq]) * 1000)
                print(f"  seq {seq}: {results[-1]:.0f} ms (±100 ms polling)", flush=True)
        time.sleep(0.2)
    report("hub reading -> CoreIOT (sensor -> dashboard)", results, 3000)


def mode_alarm(args):
    """Waits for greenhouse/climate/temperature (Rule1, > 35 °C), then for the CoreIOT alarm."""
    cloud = CoreIot()
    dev = cloud.device_id("Climate")
    results = []
    hot = threading.Event()
    t_hot = [0.0]

    def on_message(client, userdata, msg):
        t_hot[0] = time.time()
        hot.set()

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="latency-alarm")
    c.on_message = on_message
    c.connect(args.host, args.port)
    c.subscribe("greenhouse/climate/temperature")
    c.loop_start()
    for i in range(args.runs):
        print(f"run {i + 1}: heat the SHT30 above 35 °C (simulator: mosquitto_pub -t sim/greenhouse/heat -m on),"
              " then cool it again so the alarm clears")
        hot.clear()
        hot.wait()
        for _ in range(100):
            page = cloud.call("GET", f"/api/alarm/DEVICE/{dev}?pageSize=1&page=0&sortProperty=createdTime&sortOrder=DESC")
            alarms = page.get("data", [])
            if alarms and alarms[0]["createdTime"] / 1000 >= t_hot[0] - 1:
                results.append(alarms[0]["createdTime"] - t_hot[0] * 1000)
                print(f"  alarm after {results[-1]:.0f} ms", flush=True)
                break
            time.sleep(0.2)
    report("> 35 °C -> CoreIOT alarm (add the phone notification time by stopwatch)", results, 10000)


def main():
    ap = argparse.ArgumentParser(description="Ch. 4 latency measurements")
    ap.add_argument("mode", choices=["local-rpc", "rpc", "sensor", "alarm"])
    ap.add_argument("--runs", type=int, default=15)
    ap.add_argument("--host", default="localhost", help="local MQTT broker")
    ap.add_argument("--port", type=int, default=1883)
    # 127.0.0.1, not "localhost": on Windows "localhost" tries IPv6 first and adds ~2 s per request
    ap.add_argument("--gateway", default="http://127.0.0.1:5000", help="gateway web page URL")
    args = ap.parse_args()
    {"local-rpc": mode_local_rpc, "rpc": mode_rpc, "sensor": mode_sensor, "alarm": mode_alarm}[args.mode](args)


if __name__ == "__main__":
    main()
