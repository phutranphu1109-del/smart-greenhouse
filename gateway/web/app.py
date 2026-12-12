# F07 / T10 – monitoring + control page on the local gateway. Works with no internet:
# no CDN, the chart is drawn by our own JS in static/app.js.
import logging
import threading
import time

from flask import Flask, jsonify, render_template, request

RELAY_METHODS = {"pump": "setPump", "fan": "setFan", "light": "setLight", "mister": "setMister"}


def create_app(gh, history):
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def state():
        now = time.time()
        return jsonify({
            "pots": gh.pots, "climate": gh.climate, "relays": gh.relays, "hub": gh.hub,
            "tank_empty": gh.tank_empty, "forecast": gh.forecasts,
            "coreiot_connected": gh.cloud.connected,
            "age_s": {d: round(now - t) for d, t in gh.last_seen.items()},
        })

    @app.get("/api/history")
    def hist():
        device = request.args.get("device", "Pot A")
        key = request.args.get("key", "moisture")
        hours = float(request.args.get("hours", 6))
        return jsonify(history.series(device, key, hours))

    @app.get("/api/events")
    def events():
        return jsonify(history.events(limit=int(request.args.get("limit", 30))))

    @app.post("/api/relay/<name>")
    def relay(name):
        if name not in RELAY_METHODS:
            return jsonify({"success": False, "error": "unknown relay"}), 404
        on = bool((request.get_json(silent=True) or {}).get("on"))
        return jsonify(gh.do_command(RELAY_METHODS[name], on, source="gateway page"))

    return app


def run_in_thread(app, host, port):
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # don't flood the gateway log
    t = threading.Thread(target=lambda: app.run(host=host, port=port, use_reloader=False, threaded=True),
                         daemon=True)
    t.start()
    return t
