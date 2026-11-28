const map = initMap();
const markers = { amb: {}, vol: {} };
let pending = null, pendingMarker = null, congestionMode = false;
const routeLayers = {};

const log = (msg) => {
  const li = document.createElement("li");
  li.textContent = new Date().toLocaleTimeString() + " - " + msg;
  document.getElementById("log").prepend(li);
};

function drawAmbulance(a) {
  if (markers.amb[a.id]) markers.amb[a.id].setLatLng([a.lat, a.lng]);
  else markers.amb[a.id] = L.marker([a.lat, a.lng], { icon: emoji("🚑") }).addTo(map).bindTooltip(a.name);
}
function drawVolunteer(v) {
  if (markers.vol[v.id]) return markers.vol[v.id].setLatLng([v.lat, v.lng]);
  markers.vol[v.id] = L.marker([v.lat, v.lng], { icon: emoji(v.verified ? "🧑‍⚕️" : "👤") }).addTo(map)
    .bindTooltip(v.name + (v.verified ? "" : " (unverified)"));
}
const drawZone = (z) => L.circle([z.lat, z.lng], { radius: z.radius_m, color: "orange" }).addTo(map).bindTooltip("Congestion");

function drawIncident(inc) {
  L.marker([inc.lat, inc.lng], { icon: emoji("🚨") }).addTo(map).bindTooltip(inc.id + " " + inc.type);
  if (inc.ambulance_route) {
    routeLayers[inc.id] = L.polyline(inc.ambulance_route.coords, { color: "#d62828", weight: 5 }).addTo(map);
    map.fitBounds(routeLayers[inc.id].getBounds(), { padding: [40, 40] });
  }
}

async function init() {
  const s = await (await fetch(API + "/api/state")).json();
  s.ambulances.forEach(drawAmbulance);
  s.volunteers.forEach(drawVolunteer);
  s.congestion.forEach(drawZone);
  s.incidents.forEach(drawIncident);
}
init();

map.on("click", async (e) => {
  if (congestionMode) {
    congestionMode = false;
    await post("/api/congestion", { lat: e.latlng.lat, lng: e.latlng.lng });
    return;
  }
  pending = e.latlng;
  if (pendingMarker) map.removeLayer(pendingMarker);
  pendingMarker = L.marker(e.latlng, { icon: emoji("📍") }).addTo(map);
  document.getElementById("dispatch").disabled = false;
});

document.getElementById("congestion").onclick = () => { congestionMode = true; log("Click the map to place a congestion zone"); };
document.getElementById("reset").onclick = async () => { await post("/api/reset"); location.reload(); };
document.getElementById("dispatch").onclick = async () => {
  if (!pending) return;
  await post("/api/incidents", {
    lat: pending.lat, lng: pending.lng,
    type: document.getElementById("type").value, notes: document.getElementById("notes").value,
    auto_accept: document.getElementById("autoAccept").checked,
  });
};

connectWS("/ws/dispatcher", (m) => {
  if (m.type === "incident_created") {
    const i = m.incident;
    drawIncident(i);
    log(`${i.id}: ${i.type}. Ambulance ${i.ambulance_id || "NONE"}` +
      (i.ambulance_route ? ` (ETA ${fmtEta(i.ambulance_route.eta_s)})` : "") +
      `, ${i.alerted_volunteers.length} volunteer(s) alerted`);
  } else if (m.type === "ambulance_position") {
    const mk = markers.amb[m.id];
    mk?.setLatLng([m.lat, m.lng]);
    mk?.setTooltipContent(`${m.id} - ETA ${fmtEta(m.eta_s)}`);
  } else if (m.type === "volunteer_position") {
    const mk = markers.vol[m.id];
    mk?.setLatLng([m.lat, m.lng]);
    if (m.eta_s !== undefined) mk?.setTooltipContent(`${m.id} - ETA ${fmtEta(m.eta_s)}`);
  } else if (m.type === "responder_accepted") {
    log(`${m.volunteer.name} accepted ${m.incident_id} and is on the way`);
    if (m.route) L.polyline(m.route, { color: "#2a9d4b", weight: 4, dashArray: "6 8" }).addTo(map);
  } else if (m.type === "volunteer_arrived") {
    log(`${m.name} reached ${m.incident_id}. Starting first aid`);
  } else if (m.type === "ambulance_arrived") {
    log(`${m.id} arrived at ${m.incident_id}. Handover to paramedics`);
  } else if (m.type === "congestion_added") {
    drawZone(m.zone); log("Congestion zone added");
  }
});
