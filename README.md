# Golden-Hour Ambulance & Bystander First-Responder Network

## Run (VS Code terminal)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Open two browser tabs:
- Dispatcher: http://localhost:8000/dispatcher.html
- Responder:  http://localhost:8000/responder.html (choose VOL-1, click "Go on duty")

## Demo script
1. Responder tab: go on duty as VOL-1 (and VOL-2 in another tab).
2. Dispatcher tab: optionally mark a congestion zone, then click the map near VOL-1 (within 500 m) and Dispatch.
3. Watch the ambulance route + movement; the volunteer gets an alert, accepts, and sees directions and stabilization steps.
4. VOL-3 is far away and VOL-4 is unverified, so neither is alerted.

## Notes
- Public OSRM has no live traffic. Congestion zones simulate bottlenecks; replace with a real traffic feed later.
- Stabilization steps are general first-aid text and must be reviewed by medical professionals before real use.
