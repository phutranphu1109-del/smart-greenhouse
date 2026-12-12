# F04, F07 / T08 – translate between CoreIOT RPCs and Tasmota MQTT topics.
# Kept free of any MQTT code so it can be unit-tested on its own.
import json

# Friendly key for each relay, used in telemetry and on the web pages.
RELAY_NAMES = {1: "pump", 2: "fan", 3: "light", 4: "mister"}


def _to_on_off(params):
    """RPC params can arrive as true/false, "true", 1, "ON" or {"value": true}."""
    if isinstance(params, dict):
        params = params.get("value", params.get("state"))
    if isinstance(params, str):
        return "ON" if params.strip().lower() in ("true", "on", "1") else "OFF"
    return "ON" if params else "OFF"


def rpc_to_command(method, params, topic, relays):
    """setPump(true) -> ("cmnd/greenhouse/Power1", "ON").

    relays maps RPC method -> relay number, e.g. {"setPump": 1}.
    Returns None if the method is not a relay setter.
    """
    if method not in relays:
        return None
    return f"cmnd/{topic}/Power{relays[method]}", _to_on_off(params)


def get_method_relay(method, relays):
    """getPump -> 1. The CoreIOT switch widget calls getXxx to read the state."""
    if not method.startswith("get"):
        return None
    return relays.get("set" + method[3:])


def parse_power_topic(mqtt_topic, payload, topic):
    """stat/greenhouse/POWER2 "ON" -> {"fan": True}. Other topics -> {}."""
    prefix = f"stat/{topic}/POWER"
    if not mqtt_topic.startswith(prefix):
        return {}
    number = mqtt_topic[len(prefix):] or "1"  # a 1-relay device sends plain POWER
    if not number.isdigit() or int(number) not in RELAY_NAMES:
        return {}
    return {RELAY_NAMES[int(number)]: payload.strip().upper() == "ON"}


def parse_state(payload):
    """tele/greenhouse/STATE or stat/greenhouse/RESULT JSON -> relay states."""
    try:
        data = json.loads(payload)
    except ValueError:
        return {}
    states = {}
    for number, name in RELAY_NAMES.items():
        value = data.get(f"POWER{number}")
        if value is not None:
            states[name] = str(value).upper() == "ON"
    return states


def parse_sensor(payload):
    """tele/greenhouse/SENSOR JSON -> {"temperature", "humidity", "light"}.

    Example input:
    {"Time":"...","SHT3X":{"Temperature":28.1,"Humidity":61.0},"BH1750":{"Illuminance":350}}
    Missing sensors are skipped, so one unplugged sensor doesn't drop the other.
    """
    try:
        data = json.loads(payload)
    except ValueError:
        return {}
    values = {}
    sht = data.get("SHT3X") or {}
    if "Temperature" in sht:
        values["temperature"] = float(sht["Temperature"])
    if "Humidity" in sht:
        values["humidity"] = float(sht["Humidity"])
    bh = data.get("BH1750") or {}
    if "Illuminance" in bh:
        values["light"] = float(bh["Illuminance"])
    return values
