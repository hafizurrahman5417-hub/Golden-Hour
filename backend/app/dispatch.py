import asyncio
import os
import uuid
from datetime import datetime, timezone

from .geo import haversine_m
from .protocols import PROTOCOLS
from .routing import get_routes, best_route
from .store import AMBULANCES, VOLUNTEERS, INCIDENTS, CONGESTION
from .ws import manager

VOLUNTEER_RADIUS_M = int(os.getenv("VOLUNTEER_RADIUS_M", "500"))
VOLUNTEER_ROUTES: dict = {}  # (incident_id, volunteer_id) -> walking route


def _point_at(coords, frac):
    """Smoothly interpolate a point along a polyline (frac from 0 to 1)."""
    pos = frac * (len(coords) - 1)
    i = int(pos)
    j = min(i + 1, len(coords) - 1)
    t = pos - i
    return [coords[i][0] + (coords[j][0] - coords[i][0]) * t,
            coords[i][1] + (coords[j][1] - coords[i][1]) * t]


async def create_incident(payload) -> dict:
    inc_id = "INC-" + uuid.uuid4().hex[:6].upper()
    target = (payload.lat, payload.lng)
    incident = {
        "id": inc_id, "type": payload.type, "notes": payload.notes,
        "lat": payload.lat, "lng": payload.lng, "status": "dispatching",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "ambulance_id": None, "ambulance_route": None,
        "alerted_volunteers": [], "responders": [],
    }
    INCIDENTS[inc_id] = incident

    # ---- 1) Ambulance: evaluate the 3 nearest free units, pick lowest adjusted ETA
    free = [a for a in AMBULANCES.values() if a["status"] == "available"]
    free.sort(key=lambda a: haversine_m(a["lat"], a["lng"], *target))
    best = None
    for amb in free[:3]:
        routes = await get_routes((amb["lat"], amb["lng"]), target, "car")
        route = best_route(routes, CONGESTION)
        if best is None or route["eta_s"] < best[1]["eta_s"]:
            best = (amb, route)
    if best:
        amb, route = best
        amb["status"] = "en_route"
        incident["ambulance_id"] = amb["id"]
        incident["ambulance_route"] = {k: route[k] for k in ("coords", "eta_s", "distance_m", "fallback")}
        incident["status"] = "ambulance_en_route"
        asyncio.create_task(_simulate_ambulance(incident, amb, route))

    # ---- 2) Volunteers: verified + available + within radius
    nearby = [v for v in VOLUNTEERS.values()
              if v["verified"] and v["status"] == "available"
              and haversine_m(v["lat"], v["lng"], *target) <= VOLUNTEER_RADIUS_M]
    for v in nearby:
        routes = await get_routes((v["lat"], v["lng"]), target, "foot")
        route = min(routes, key=lambda r: r["duration_s"])
        VOLUNTEER_ROUTES[(inc_id, v["id"])] = route
        incident["alerted_volunteers"].append(v["id"])
        await manager.to_volunteer(v["id"], {
            "type": "alert", "incident": _public(incident),
            "route": route, "protocol": PROTOCOLS[payload.type],
        })
        if payload.auto_accept:
            asyncio.create_task(_auto_accept(inc_id, v["id"], route))

    await manager.to_dispatchers({"type": "incident_created", "incident": incident})
    return incident


def _public(inc: dict) -> dict:
    return {k: inc[k] for k in ("id", "type", "notes", "lat", "lng", "status")}


async def accept(incident_id: str, volunteer_id: str) -> dict:
    inc = INCIDENTS.get(incident_id)
    vol = VOLUNTEERS.get(volunteer_id)
    if not inc or not vol:
        return {"ok": False, "error": "not found"}
    if volunteer_id not in inc["alerted_volunteers"]:
        return {"ok": False, "error": "volunteer was not alerted for this incident"}
    if volunteer_id in inc["responders"]:  # already accepted, don't start a second walk
        return {"ok": True, "protocol": PROTOCOLS[inc["type"]]}

    vol["status"] = "responding"
    inc["responders"].append(volunteer_id)
    route = VOLUNTEER_ROUTES[(incident_id, volunteer_id)]
    await manager.to_dispatchers({"type": "responder_accepted", "incident_id": incident_id,
                                  "volunteer": vol, "route": route["coords"]})
    asyncio.create_task(_simulate_volunteer(inc, vol, route))
    return {"ok": True, "protocol": PROTOCOLS[inc["type"]]}


async def _auto_accept(incident_id: str, volunteer_id: str, route: dict):
    """Demo mode: the volunteer accepts a few seconds after being alerted."""
    await asyncio.sleep(3)
    if incident_id not in INCIDENTS:
        return
    res = await accept(incident_id, volunteer_id)
    if res.get("ok"):
        await manager.to_volunteer(volunteer_id, {"type": "auto_accepted", "route": route,
                                                  "protocol": res["protocol"]})


async def _simulate_volunteer(incident: dict, vol: dict, route: dict):
    """Walk the volunteer to the incident. Duration is scaled against the
    ambulance's simulated 40 ticks so relative arrival order looks realistic."""
    coords = route["coords"]
    amb = incident.get("ambulance_route")
    if amb and amb["eta_s"] > 0:
        ticks = int(max(8, min(60, 40 * route["duration_s"] / amb["eta_s"])))
    else:
        ticks = 20
    for i in range(1, ticks + 1):
        if incident["id"] not in INCIDENTS:  # demo was reset
            return
        vol["lat"], vol["lng"] = _point_at(coords, i / ticks)
        msg = {"id": vol["id"], "lat": vol["lat"], "lng": vol["lng"],
               "eta_s": route["duration_s"] * (1 - i / ticks), "incident_id": incident["id"]}
        await manager.to_dispatchers({"type": "volunteer_position", **msg})
        await manager.to_volunteer(vol["id"], {"type": "self_position", **msg})
        await asyncio.sleep(1)
    vol["status"] = "available" if incident["status"] == "ambulance_arrived" else "on_scene"
    await manager.to_dispatchers({"type": "volunteer_arrived", "incident_id": incident["id"],
                                  "id": vol["id"], "name": vol["name"]})
    await manager.to_volunteer(vol["id"], {"type": "arrived", "incident_id": incident["id"]})


async def _simulate_ambulance(incident: dict, amb: dict, route: dict):
    """Demo helper: replays the route in ~40 ticks so judges see movement."""
    coords = route["coords"]
    ticks = 40
    for i in range(1, ticks + 1):
        if incident["id"] not in INCIDENTS:  # demo was reset
            return
        amb["lat"], amb["lng"] = _point_at(coords, i / ticks)
        remaining = route["eta_s"] * (1 - i / ticks)
        await manager.to_dispatchers({"type": "ambulance_position", "id": amb["id"],
                                      "lat": amb["lat"], "lng": amb["lng"], "eta_s": remaining,
                                      "incident_id": incident["id"]})
        await asyncio.sleep(1)
    incident["status"] = "ambulance_arrived"
    amb["status"] = "available"
    await manager.to_dispatchers({"type": "ambulance_arrived", "incident_id": incident["id"], "id": amb["id"]})
    for vid in incident["responders"]:
        if VOLUNTEERS[vid]["status"] != "responding":
            VOLUNTEERS[vid]["status"] = "available"
        await manager.to_volunteer(vid, {"type": "handover", "incident_id": incident["id"]})
