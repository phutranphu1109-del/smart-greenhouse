# F05 / T01 – DHT20 (AHT20, I2C 0x38) + fan rule as a Tasmota Berry script.
# Why: the stock tasmota32s3 build has no AHT2x driver (I2CDriver43 missing), so Rule1 in
# yolo_bit_setup.txt never fires. This reads the sensor itself and runs the same rule:
# fan (Power2) ON above 32 °C, OFF below 30 °C. Saved on the board as autoexec.be.

class AHT20
  var wire, temp, hum, hot
  def init()
    self.hot = false
    self.wire = tasmota.wire_scan(0x38)
    if self.wire self.wire.write_bytes(0x38, 0xBE, bytes("0800")) end   # calibrate once
  end
  def every_second()
    if !self.wire return end
    self.wire.write_bytes(0x38, 0xAC, bytes("3300"))                   # start a measurement
    tasmota.delay(80)
    self.wire._request_from(0x38, 6)
    var b = []
    while self.wire._available() b.push(self.wire._read()) end
    if size(b) < 6 return end
    var rh = (b[1] << 12) | (b[2] << 4) | (b[3] >> 4)
    var rt = ((b[3] & 0x0F) << 16) | (b[4] << 8) | b[5]
    self.hum = rh * 100.0 / 1048576
    self.temp = rt * 200.0 / 1048576 - 50
    # Act only when crossing a threshold (like Var2 in Rule2), so a manual OFF while it is still
    # hot sticks instead of being switched back on the next second.
    if self.temp > 32 && !self.hot self.hot = true  tasmota.cmd("Power2 ON") end
    if self.temp < 30 && self.hot  self.hot = false tasmota.cmd("Power2 OFF") end
  end
  def json_append()
    if self.temp == nil return end
    tasmota.response_append(format(',"DHT20":{"Temperature":%.1f,"Humidity":%.1f}', self.temp, self.hum))
  end
  def web_sensor()
    if self.temp == nil return end
    tasmota.web_send(format("{s}DHT20 temperature{m}%.1f °C{e}{s}DHT20 humidity{m}%.1f %%{e}", self.temp, self.hum))
  end
end

aht20 = AHT20()
tasmota.add_driver(aht20)
