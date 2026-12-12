// F07 / T10 – gateway page logic: poll /api/state every 2 s, buttons -> /api/relay/<name>
const LABELS = { ok: "OK", water_soon: "Water soon", water_now: "Water now", overwatered: "Overwatered" };
let relays = {};

async function getJSON(url) { const r = await fetch(url); return r.json(); }

function fmt(v, unit, digits = 1) { return v === undefined || v === null ? "–" : `${Number(v).toFixed(digits)} ${unit}`; }

async function refresh() {
  try {
    const s = await getJSON("/api/state");
    for (const pot of ["A", "B"]) {
      const card = document.getElementById("pot-" + pot), p = s.pots[pot] || {}, f = s.forecast[pot] || {};
      card.querySelector(".big").textContent = fmt(p.moisture, "%");
      const pred = card.querySelector(".pred");
      pred.textContent = p.prediction ? `${LABELS[p.prediction] || p.prediction} (${Math.round((p.confidence || 0) * 100)}%)` : "no data";
      pred.className = "pred " + (p.prediction || "");
      const h = f.hours_to_water;
      card.querySelector(".small").textContent =
        (h === null || h === undefined ? "Forecast: not drying / not enough data" : `Forecast: needs water in ~${h.toFixed(1)} h`) +
        (p.seq ? ` · seq ${p.seq} · fw ${p.fw_version}` : "");
    }
    document.getElementById("temperature").textContent = fmt(s.climate.temperature, "°C");
    document.getElementById("humidity").textContent = fmt(s.climate.humidity, "%", 0);
    document.getElementById("light").textContent = fmt(s.climate.light, "lux", 0);
    document.getElementById("tank").textContent = s.tank_empty ? "EMPTY – pump blocked" : "OK";
    const cloud = document.getElementById("cloud");
    cloud.textContent = s.coreiot_connected ? "CoreIOT connected" : "CoreIOT offline (local still works)";
    cloud.className = "pill " + (s.coreiot_connected ? "ok" : "bad");
    relays = s.relays;
    document.querySelectorAll("[data-relay]").forEach(b => b.classList.toggle("on", !!relays[b.dataset.relay]));
  } catch (e) { document.getElementById("cloud").textContent = "gateway not reachable"; }
}

async function refreshSlow() {
  const hours = document.getElementById("hours").value;
  const [a, b] = await Promise.all([
    getJSON(`/api/history?device=Pot A&key=moisture&hours=${hours}`),
    getJSON(`/api/history?device=Pot B&key=moisture&hours=${hours}`)]);
  drawChart(a, b, hours);
  const ev = await getJSON("/api/events?limit=20");
  document.getElementById("events").innerHTML = ev.map(([ts, kind, detail]) =>
    `<tr><td>${new Date(ts * 1000).toLocaleString()}</td><td>${kind}</td><td>${detail}</td></tr>`).join("");
}

function drawChart(a, b, hours) {
  const c = document.getElementById("chart"), ctx = c.getContext("2d"), W = c.width, H = c.height, pad = 30;
  const css = getComputedStyle(document.documentElement);
  ctx.clearRect(0, 0, W, H);
  const t1 = Date.now() / 1000, t0 = t1 - hours * 3600;
  const x = t => pad + (t - t0) / (t1 - t0) * (W - pad - 10);
  const y = v => H - pad - v / 100 * (H - pad - 10);
  ctx.strokeStyle = css.getPropertyValue("--line"); ctx.fillStyle = css.getPropertyValue("--muted");
  ctx.font = "12px system-ui";
  for (const v of [0, 25, 50, 75, 100]) {          // grid + % labels
    ctx.beginPath(); ctx.moveTo(pad, y(v)); ctx.lineTo(W - 10, y(v)); ctx.stroke();
    ctx.fillText(v, 2, y(v) + 4);
  }
  ctx.setLineDash([5, 4]); ctx.strokeStyle = css.getPropertyValue("--warn");
  ctx.beginPath(); ctx.moveTo(pad, y(30)); ctx.lineTo(W - 10, y(30)); ctx.stroke(); ctx.setLineDash([]);
  for (const [data, color] of [[a, "--a"], [b, "--b"]]) {
    ctx.strokeStyle = css.getPropertyValue(color); ctx.lineWidth = 2; ctx.beginPath();
    data.forEach(([t, v], i) => i ? ctx.lineTo(x(t), y(v)) : ctx.moveTo(x(t), y(v)));
    ctx.stroke(); ctx.lineWidth = 1;
  }
}

document.querySelectorAll("[data-relay]").forEach(b => b.addEventListener("click", async () => {
  const name = b.dataset.relay;
  const r = await fetch(`/api/relay/${name}`, { method: "POST", headers: { "Content-Type": "application/json" },
                                                body: JSON.stringify({ on: !relays[name] }) });
  const res = await r.json();
  if (!res.success) alert("Command refused: " + res.error);
  setTimeout(refresh, 300);
}));
document.getElementById("hours").addEventListener("change", refreshSlow);
refresh(); refreshSlow();
setInterval(refresh, 2000);
setInterval(refreshSlow, 15000);
