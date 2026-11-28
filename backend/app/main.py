from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import dispatch
from .models import IncidentCreate, LocationUpdate, AcceptRequest, CongestionZone
from .store import AMBULANCES, VOLUNTEERS, INCIDENTS, CONGESTION, restore_positions
from .ws import manager

app = FastAPI(title="Golden-Hour Responder Network")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/api/state")
def state():
    return {"ambulances": list(AMBULANCES.values()), "volunteers": list(VOLUNTEERS.values()),
            "incidents": list(INCIDENTS.values()), "congestion": CONGESTION}


@app.post("/api/incidents")
async def create_incident(payload: IncidentCreate):
    return await dispatch.create_incident(payload)


@app.post("/api/incidents/{incident_id}/accept")
async def accept(incident_id: str, body: AcceptRequest):
    return await dispatch.accept(incident_id, body.volunteer_id)


@app.post("/api/volunteers/{vid}/location")
async def volunteer_location(vid: str, loc: LocationUpdate):
    if vid not in VOLUNTEERS:
        return {"ok": False}
    VOLUNTEERS[vid].update(lat=loc.lat, lng=loc.lng)
    await manager.to_dispatchers({"type": "volunteer_position", "id": vid, "lat": loc.lat, "lng": loc.lng})
    return {"ok": True}


@app.post("/api/congestion")
async def add_congestion(zone: CongestionZone):
    CONGESTION.append(zone.model_dump())
    await manager.to_dispatchers({"type": "congestion_added", "zone": zone.model_dump()})
    return {"ok": True, "count": len(CONGESTION)}


@app.post("/api/reset")
def reset():
    INCIDENTS.clear()
    CONGESTION.clear()
    restore_positions()
    return {"ok": True}


@app.websocket("/ws/dispatcher")
async def ws_dispatcher(ws: WebSocket):
    await manager.add_dispatcher(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.remove(ws)


@app.websocket("/ws/volunteer/{vid}")
async def ws_volunteer(ws: WebSocket, vid: str):
    await manager.add_volunteer(vid, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.remove(ws)


# Serve the dashboards from the same origin: http://localhost:8000/dispatcher.html
FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
