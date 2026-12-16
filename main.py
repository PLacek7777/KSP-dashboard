import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
# import krpc
import tests as krpc

conn = krpc.connect(name="Willson", address="192.168.50.200")
ship = conn.space_center.active_vessel
name = ship.name

frame = ship.orbit.body.reference_frame
flight = ship.flight(frame)

clients: set[WebSocket] = set()

def is_in_orbit() -> bool:
    return ship.situation == conn.space_center.VesselSituation.orbiting

async def brodcast_json(payload: dict):
    stale = []
    for ws in list(clients):
        try:
            await ws.send_json(payload)
        except Exception:
            stale.append(ws)
    for ws in stale:
        clients.discard(ws)

def get_ticktele():
    alt = round(flight.surface_altitude)
    ias = round(ship.orbit.speed)
    if not is_in_orbit(): ias = round(flight.true_air_speed)
    vs = round(flight.vertical_speed)
    q = round(flight.dynamic_pressure/1000)
    ap = round(ship.orbit.apoapsis_altitude/1000)
    pe = round(ship.orbit.periapsis_altitude/1000)

    if pe < 0: pe = 0

    return {
        "contains": "ticktele",
        "alt": alt,
        "ias": ias,
        "vs": vs,
        "q": q,
        "ap": ap,
        "pe": pe
    }

async def get_info():
    return {
    "contains": "info",
    "activeV": ship.name,
    "vessels": [v.name for v in conn.space_center.vessels],
    #"sasModes": [mode.name for mode in ship.control.available_sas_modes]
    }
async def handle_sas (args):
    ship.control.sas = args[0]

async def handle_rcs (args):
    ship.control.rcs = args[0]

async def handle_stage (args):
    ship.control.activate_next_stage()

async def handle_getInfo(ws):
    info = await get_info()
    await ws.send_json(info)

event_handlers = {
    "sas": handle_sas,
    "rcs": handle_rcs,
    "stage": handle_stage
}

async def brodcast_loop():
    while True:
        if clients:
            telemetry = await asyncio.to_thread(get_ticktele)
            await brodcast_json(telemetry)

        await asyncio.sleep(0.8)

handlers = {
    "sas": handle_sas,
    "rcs": handle_rcs
}

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(brodcast_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

app = FastAPI(lifespan=lifespan)

app.mount("/icons", StaticFiles(directory="icons"), name="icons")

@app.get("/")
async def index():
    return FileResponse("index.html")

@app.get("/index.css")
async def styles():
    return FileResponse("index.css", media_type="text/css")

@app.get("/index.js")
async def script():
    return FileResponse("index.js", media_type="application/javascript")

@app.websocket("/telemetry")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        while True:
                data = await ws.receive_json()
                contains = data.get("contains")

                if contains == "event":
                    handler = handlers.get(data.get("event"))
                    if handler:
                        await handler(data.get("args"))
                elif contains == "getInfo":
                    await handle_getInfo(ws)
    except WebSocketDisconnect:
        clients.discard(ws)
