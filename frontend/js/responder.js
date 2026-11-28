const map = initMap();
let me = null, meMarker = null, routeLine = null, current = null, vid = null, walking = false;

document.getElementById("connect").onclick = () => {
  vid = document.getElementById("vid").value;
  document.getElementById("status").textContent = "On duty as " + vid + ". Waiting for alerts...";
  connectWS("/ws/volunteer/" + vid, onMessage);
  fetch(API + "/api/state").then(r => r.json()).then(s => {
    const v = s.volunteers.find(x => x.id === vid);
    if (v) setMe([v.lat, v.lng]);
  });
};

function setMe(ll, recenter = true) {
  me = ll;
  if (meMarker) meMarker.setLatLng(ll); else meMarker = L.marker(ll, { icon: emoji("🧑‍⚕️") }).addTo(map);
  if (recenter) map.setView(ll, 16);
}

map.on("click", (e) => {
  if (!vid || walking) return;   // ignore manual moves while walking to the incident
  setMe([e.latlng.lat, e.latlng.lng]);
  post(`/api/volunteers/${vid}/location`, { lat: e.latlng.lat, lng: e.latlng.lng });
});

function list(id, items) {
  const el = document.getElementById(id);
  el.innerHTML = "";
  items.forEach((t) => { const li = document.createElement("li"); li.textContent = t; el.appendChild(li); });
}

function onMessage(m) {
  if (m.type === "alert") {
    current = m;
    document.getElementById("alertBox").innerHTML =
      `<div class="alert"><b>🚨 ${m.incident.type.replace("_", " ").toUpperCase()}</b><br>` +
      `${fmtEta(m.route.duration_s)} on foot, ${Math.round(m.route.distance_m)} m away.<br>` +
      `<button class="ok" id="accept">Accept and respond</button></div>`;
    if (routeLine) map.removeLayer(routeLine);
    routeLine = L.polyline(m.route.coords, { color: "#2a9d4b", weight: 5 }).addTo(map);
    L.marker([m.incident.lat, m.incident.lng], { icon: emoji("🚨") }).addTo(map);
    map.fitBounds(routeLine.getBounds(), { padding: [40, 40] });
    document.getElementById("accept").onclick = accept;
  } else if (m.type === "handover") {
    walking = false;
    document.getElementById("alertBox").innerHTML = `<div class="alert">Paramedics have arrived. Hand over and give a short report. Thank you!</div>`;
  } else if (m.type === "auto_accepted") {
    walking = true;
    list("steps", m.route.steps);
    list("protocol", m.protocol);
    const btn = document.getElementById("accept");
    if (btn) btn.disabled = true;
  } else if (m.type === "self_position") {
    setMe([m.lat, m.lng], false);
    document.getElementById("status").textContent = `Heading to patient. ETA ${fmtEta(m.eta_s)}`;
  } else if (m.type === "arrived") {
    document.getElementById("status").textContent = "You have arrived. Start stabilization now.";
    document.getElementById("alertBox").innerHTML =
      `<div class="alert"><b>✅ You are at the scene.</b><br>Follow the stabilization steps below until paramedics arrive.</div>`;
  }
}

async function accept() {
  const res = await post(`/api/incidents/${current.incident.id}/accept`, { volunteer_id: vid });
  if (!res.ok) return alert(res.error);
  walking = true;
  list("steps", current.route.steps);
  list("protocol", res.protocol);
  document.getElementById("accept").disabled = true;
}
