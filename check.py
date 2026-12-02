import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

clients: set[WebSocket] = set()

async def brodcast_json(payload: dict):
    stale = []
    for ws in list(clients):
        try:
            await ws.send_json(payload)
            print("Sending json")
        except Exception:
            stale.append(ws)
    for ws in stale:
        clients.discard(ws)

def get_ticktele():
    print("Getting ticktele")
    return {
        "contains": "ticktele",
        "alt": 100,
        "ias": 20,
        "vs": -4,
        "q": 500
    }

async def get_info():
    print("Getting info")
    return {
    "contains": "info",
    "activeV": "active vessel",
    "activeSC": "active space center",
    "vessels": ["X-1", "X-2", "X-3"]
    }

async def handle_event(ws, data):
    print(data)

async def handle_getInfo(ws):
    info = await get_info()
    await ws.send_json(info)

async def brodcast_loop():
    while True:
        if clients:
            telemetry = await asyncio.to_thread(get_ticktele)
            await brodcast_json(telemetry)

        await asyncio.sleep(0.8)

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
                await handle_event(ws, data)
            elif contains == "getInfo":
                await handle_getInfo(ws)
            else:
                print("Unnknown type")
                print(data)
    except WebSocketDisconnect:
        clients.discard(ws)