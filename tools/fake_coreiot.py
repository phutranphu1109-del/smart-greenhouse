# F07 / T08, T15 – stand-in for CoreIOT when testing the gateway without an account/internet.
# Run a second broker on port 1884 (see tools/test_broker.yaml), point gateway coreiot.host/port
# at it, then:
#   python tools/fake_coreiot.py                       # print everything the gateway sends up
#   python tools/fake_coreiot.py --rpc setPump true    # also send one RPC like a dashboard switch
import argparse
import json
import time

import paho.mqtt.client as mqtt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=1884)
    ap.add_argument("--device", default="Relays")
    ap.add_argument("--rpc", nargs=2, metavar=("METHOD", "PARAMS"), help="e.g. setFan true")
    args = ap.parse_args()

    def on_message(client, userdata, msg):
        print(f"{time.strftime('%H:%M:%S')} {msg.topic:22} {msg.payload.decode()[:200]}", flush=True)

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="fake-coreiot")
    c.on_message = on_message
    c.connect(args.host, args.port)
    c.subscribe("v1/gateway/#")
    c.loop_start()
    if args.rpc:
        time.sleep(1)
        method, params = args.rpc
        req = {"device": args.device, "data": {"id": int(time.time()) % 100000, "method": method,
                                               "params": json.loads(params)}}
        c.publish("v1/gateway/rpc", json.dumps(req))
        print("sent", req)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        c.loop_stop()


if __name__ == "__main__":
    main()
