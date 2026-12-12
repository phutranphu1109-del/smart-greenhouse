# F04, F07 / T08 – unit tests for the RPC <-> Tasmota translation.
# Run: python -m pytest gateway/tests
from gateway.bridge import tasmota_mapper as tm

RELAYS = {"setPump": 1, "setFan": 2, "setLight": 3, "setMister": 4}


def test_set_methods_map_to_power_topics():
    assert tm.rpc_to_command("setPump", True, "greenhouse", RELAYS) == ("cmnd/greenhouse/Power1", "ON")
    assert tm.rpc_to_command("setFan", False, "greenhouse", RELAYS) == ("cmnd/greenhouse/Power2", "OFF")
    assert tm.rpc_to_command("setLight", True, "greenhouse", RELAYS) == ("cmnd/greenhouse/Power3", "ON")
    assert tm.rpc_to_command("setMister", False, "greenhouse", RELAYS) == ("cmnd/greenhouse/Power4", "OFF")


def test_params_in_different_shapes():
    for p in ("true", "ON", 1, {"value": True}):
        assert tm.rpc_to_command("setPump", p, "greenhouse", RELAYS)[1] == "ON"
    for p in ("false", "off", 0, None, {"value": False}):
        assert tm.rpc_to_command("setPump", p, "greenhouse", RELAYS)[1] == "OFF"


def test_unknown_method_is_ignored():
    assert tm.rpc_to_command("reboot", True, "greenhouse", RELAYS) is None


def test_get_method_relay():
    assert tm.get_method_relay("getFan", RELAYS) == 2
    assert tm.get_method_relay("setFan", RELAYS) is None
    assert tm.get_method_relay("getNothing", RELAYS) is None


def test_parse_power_topic():
    assert tm.parse_power_topic("stat/greenhouse/POWER2", "ON", "greenhouse") == {"fan": True}
    assert tm.parse_power_topic("stat/greenhouse/POWER1", "OFF", "greenhouse") == {"pump": False}
    assert tm.parse_power_topic("stat/greenhouse/POWER9", "ON", "greenhouse") == {}
    assert tm.parse_power_topic("tele/greenhouse/STATE", "{}", "greenhouse") == {}


def test_parse_state():
    payload = '{"Time":"x","POWER1":"OFF","POWER2":"ON","POWER3":"OFF","POWER4":"ON"}'
    assert tm.parse_state(payload) == {"pump": False, "fan": True, "light": False, "mister": True}
    assert tm.parse_state("not json") == {}


def test_parse_sensor():
    payload = '{"Time":"x","SHT3X":{"Temperature":28.5,"Humidity":61},"BH1750":{"Illuminance":350}}'
    assert tm.parse_sensor(payload) == {"temperature": 28.5, "humidity": 61.0, "light": 350.0}


def test_parse_sensor_with_one_sensor_missing():
    assert tm.parse_sensor('{"BH1750":{"Illuminance":120}}') == {"light": 120.0}
    assert tm.parse_sensor("garbage") == {}
