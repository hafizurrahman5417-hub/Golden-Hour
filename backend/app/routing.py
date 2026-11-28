import os
import httpx
from .geo import haversine_m

OSRM_URL = os.getenv("OSRM_URL", "https://router.project-osrm.org")
OSRM_FOOT_URL = os.getenv("OSRM_FOOT_URL", "https://routing.openstreetmap.de/routed-foot")


def _step_text(step: dict) -> str:
    m = step.get("maneuver", {})
    kind, mod = m.get("type", ""), m.get("modifier", "")
    road = step.get("name") or "the road"
    if kind == "depart":
        return f"Head out on {road}"
    if kind == "arrive":
        return "You have arrived at the incident"
    return f"{kind.replace('_', ' ').capitalize()} {mod} onto {road}".replace("  ", " ")


async def get_routes(src: tuple, dst: tuple, profile: str = "car") -> list:
    """src/dst are (lat, lng). Returns routes as dicts with coords as [lat, lng]."""
    base = OSRM_URL if profile == "car" else OSRM_FOOT_URL
    # Note: the FOSSGIS foot server expects the literal word "driving" in the path.
    url = f"{base}/route/v1/driving/{src[1]},{src[0]};{dst[1]},{dst[0]}"
    params = {"overview": "full", "geometries": "geojson", "alternatives": "true", "steps": "true"}
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()
        routes = []
        for rt in data["routes"]:
            steps = [_step_text(s) for leg in rt["legs"] for s in leg["steps"]]
            routes.append({
                "duration_s": rt["duration"],
                "distance_m": rt["distance"],
                "coords": [[lat, lng] for lng, lat in rt["geometry"]["coordinates"]],
                "steps": steps,
                "fallback": False,
            })
        return routes
    except Exception:
        # Fallback so the demo never dies if OSRM is down / rate limited
        d = haversine_m(src[0], src[1], dst[0], dst[1])
        speed = 8.3 if profile == "car" else 1.4  # m/s
        return [{"duration_s": d / speed, "distance_m": d, "coords": [list(src), list(dst)],
                 "steps": ["Head straight to the incident (offline fallback)"], "fallback": True}]


def adjusted_eta(route: dict, zones: list) -> float:
    """OSRM public servers have no live traffic, so we apply dispatcher-reported
    congestion zones as a penalty. Swap this for a real traffic feed later."""
    eta = route["duration_s"]
    for z in zones:
        if any(haversine_m(p[0], p[1], z["lat"], z["lng"]) <= z["radius_m"] for p in route["coords"]):
            eta *= z["delay_factor"]
    return eta


def best_route(routes: list, zones: list) -> dict:
    for r in routes:
        r["eta_s"] = adjusted_eta(r, zones)
    return min(routes, key=lambda r: r["eta_s"])
