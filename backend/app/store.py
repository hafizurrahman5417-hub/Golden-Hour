"""In-memory data store (swap for PostgreSQL + PostGIS after the hackathon).
Demo coordinates are around Bhopal; change them to your demo city."""

AMBULANCES = {
    "AMB-1": {"id": "AMB-1", "name": "Ambulance 1", "lat": 23.2599, "lng": 77.4126, "status": "available"},
    "AMB-2": {"id": "AMB-2", "name": "Ambulance 2", "lat": 23.2330, "lng": 77.4340, "status": "available"},
    "AMB-3": {"id": "AMB-3", "name": "Ambulance 3", "lat": 23.2800, "lng": 77.3900, "status": "available"},
}

VOLUNTEERS = {
    "VOL-1": {"id": "VOL-1", "name": "Asha (Med student)", "verified": True, "lat": 23.2420, "lng": 77.4010, "status": "available"},
    "VOL-2": {"id": "VOL-2", "name": "Ravi (Nurse)", "verified": True, "lat": 23.2440, "lng": 77.4035, "status": "available"},
    "VOL-3": {"id": "VOL-3", "name": "Meera (First-aid trained)", "verified": True, "lat": 23.2500, "lng": 77.4300, "status": "available"},
    "VOL-4": {"id": "VOL-4", "name": "Unverified user", "verified": False, "lat": 23.2425, "lng": 77.4012, "status": "available"},
}

INCIDENTS: dict = {}
CONGESTION: list = []

import copy

_INIT_AMB = copy.deepcopy(AMBULANCES)
_INIT_VOL = copy.deepcopy(VOLUNTEERS)


def restore_positions():
    for k, v in _INIT_AMB.items():
        AMBULANCES[k].update(v)
    for k, v in _INIT_VOL.items():
        VOLUNTEERS[k].update(v)
