# F01 / T06 – Ch. 4: ESP-NOW packet loss from sequence-number gaps, per pot.
# Listens to what the hub forwards (greenhouse/hub/pot/A|B). Run once with the nodes at 2 m
# and once at 10 m, e.g. for 1 hour each:
#   python tools/packet_loss.py --minutes 60 --label "2 m"
# Works with the simulator too (it fakes 1 % loss by default).
import argparse
import json
import statistics
import time

import paho.mqtt.client as mqtt


class PotStats:
    def __init__(self):
        self.first_seq = self.last_seq = None
        self.received = 0
        self.lost = 0
        self.resets = 0          # node rebooted (seq went down), e.g. after an OTA
        self.last_time = None
        self.gaps_s = []         # time between packets

    def add(self, seq, now):
        if self.last_seq is not None:
            if seq == self.last_seq:
                return           # duplicate (hub re-published the same packet)
            if seq < self.last_seq:
                self.resets += 1
            elif seq > self.last_seq + 1:
                self.lost += seq - self.last_seq - 1
            self.gaps_s.append(now - self.last_time)
        else:
            self.first_seq = seq
        self.last_seq, self.last_time = seq, now
        self.received += 1

    def loss_percent(self):
        total = self.received + self.lost
        return 100.0 * self.lost / total if total else 0.0


def main():
    ap = argparse.ArgumentParser(description="ESP-NOW packet loss from seq gaps")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--minutes", type=float, default=60)
    ap.add_argument("--label", default="", help="e.g. '2 m' or '10 m', printed in the result")
    args = ap.parse_args()

    stats = {}

    def on_message(client, userdata, msg):
        pot = msg.topic.rsplit("/", 1)[1]
        try:
            seq = int(json.loads(msg.payload)["seq"])
        except (ValueError, KeyError):
            return
        stats.setdefault(pot, PotStats()).add(seq, time.time())

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="packet-loss")
    c.on_message = on_message
    c.connect(args.host, args.port)
    c.subscribe("greenhouse/hub/pot/+")
    c.loop_start()
    end = time.time() + args.minutes * 60
    print(f"measuring for {args.minutes} min… Ctrl+C to stop early")
    try:
        while time.time() < end:
            time.sleep(10)
            print("  " + "  ".join(f"{p}: rx {s.received} lost {s.lost}" for p, s in sorted(stats.items())), flush=True)
    except KeyboardInterrupt:
        pass
    c.loop_stop()

    print(f"\n=== ESP-NOW packet loss {args.label} ===")
    losses = []
    for pot, s in sorted(stats.items()):
        losses.append(s.loss_percent())
        gaps = s.gaps_s or [0]
        print(f"Pot {pot}: received {s.received}, lost {s.lost}, loss {s.loss_percent():.2f} %, "
              f"resets {s.resets}, interval mean {statistics.mean(gaps):.1f} s "
              f"(min {min(gaps):.1f}, max {max(gaps):.1f})")
    if losses:
        print(f"loss over pots: mean {statistics.mean(losses):.2f} %, min {min(losses):.2f} %, "
              f"max {max(losses):.2f} %  (target < 2 %)")


if __name__ == "__main__":
    main()
