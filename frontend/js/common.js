const API = location.origin;
const WS_BASE = (location.protocol === "https:" ? "wss://" : "ws://") + location.host;
const DEFAULT_CENTER = [23.2599, 77.4126]; // change to your demo city

function initMap() {
  const map = L.map("map").setView(DEFAULT_CENTER, 13);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  return map;
}

const emoji = (e) => L.divIcon({ html: `<div class="pin">${e}</div>`, className: "", iconSize: [26, 26], iconAnchor: [13, 13] });

async function post(path, body) {
  const r = await fetch(API + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  return r.json();
}

function connectWS(path, onMessage) {
  const ws = new WebSocket(WS_BASE + path);
  ws.onmessage = (e) => onMessage(JSON.parse(e.data));
  ws.onclose = () => setTimeout(() => connectWS(path, onMessage), 2000);
  return ws;
}

const fmtEta = (s) => (s >= 60 ? Math.round(s / 60) + " min" : Math.round(s) + " s");
