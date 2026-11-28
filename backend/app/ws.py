from fastapi import WebSocket


class Manager:
    def __init__(self):
        self.dispatchers: set[WebSocket] = set()
        self.volunteers: dict[str, WebSocket] = {}

    async def add_dispatcher(self, ws: WebSocket):
        await ws.accept()
        self.dispatchers.add(ws)

    async def add_volunteer(self, vid: str, ws: WebSocket):
        await ws.accept()
        self.volunteers[vid] = ws

    def remove(self, ws: WebSocket):
        self.dispatchers.discard(ws)
        for k in [k for k, v in self.volunteers.items() if v is ws]:
            del self.volunteers[k]

    async def to_dispatchers(self, msg: dict):
        for ws in list(self.dispatchers):
            try:
                await ws.send_json(msg)
            except Exception:
                self.remove(ws)

    async def to_volunteer(self, vid: str, msg: dict):
        ws = self.volunteers.get(vid)
        if ws:
            try:
                await ws.send_json(msg)
            except Exception:
                self.remove(ws)


manager = Manager()
