import asyncio, base64, csv, io, json, time, os, uuid, secrets, httpx
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from .studio import Studio, Config, db, threaded, friendly
from .brain import ROOT, HOME, generate, transcribe, safe
from .platforms import save_secret, connect_youtube, provision

S = Studio()
ORIGINS = {
    "http://" + host + ":" + port
    for port in ["5173", "8000"]
    for host in ["localhost", "127.0.0.1"]
}


@asynccontextmanager
async def lifespan(app):
    threaded(S.loop)
    threaded(S.monitor)
    yield
    if S.kind or S.output:
        S.stop("EMERGENCY_STOP")
        for _ in range(90):
            if not S.stopping:
                break
            await asyncio.sleep(0.2)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.middleware("http")
async def guard(req, call):
    if (
        req.headers.get("origin") not in ORIGINS | {None}
        or req.headers.get("sec-fetch-site") == "cross-site"
    ):
        return Response(status_code=403)
    if req.method != "GET" and req.headers.get("x-studio") != "1":
        return Response(status_code=403)
    resp = await call(req)
    resp.headers.update(
        {
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        }
    )
    return resp


@app.get("/api/state")
def state():
    return S.state()


@app.get("/api/audio/{i}")
def clip(i: str):
    if not i or S.clipid != i:
        raise HTTPException(404)
    return Response(S.clip, media_type="audio/wav")


@app.get("/api/avatar")
def avatar():
    return Response((HOME / "avatar.png").read_bytes(), media_type="image/png")


@app.websocket("/api/overlay")
async def overlay(ws: WebSocket):
    if ws.headers.get("origin") not in ORIGINS or not secrets.compare_digest(
        ws.query_params.get("key", ""), S.token
    ):
        return await ws.close(code=1008)
    await ws.accept()
    try:
        while True:
            state = S.overlay()
            if state["kind"] == "preview":
                state.update(id="", line="", muted=True)
            await ws.send_json(state)
            msg = await asyncio.wait_for(ws.receive_json(), 3)
            S.sink = time.time()
            if msg.get("played") == S.clipid:
                S.played = S.clipid
            await asyncio.sleep(0.16)
    except Exception:
        return


@app.get("/api/export/{fmt}")
def export(fmt: str):
    reports = S.state()["reports"]
    data = json.dumps(reports, ensure_ascii=False, indent=2)
    if fmt == "csv":
        out = io.StringIO()
        w = csv.writer(out)
        keys = sorted({k for r in reports for k in r})
        w.writerow(keys)
        for r in reports:
            w.writerow(
                [
                    (
                        "'"
                        if str(r.get(k, "")).lstrip().startswith(("=", "+", "-", "@"))
                        else ""
                    )
                    + str(r.get(k, ""))
                    for k in keys
                ]
            )
        data = out.getvalue()
    elif fmt == "pdf":
        from reportlab.pdfgen.canvas import Canvas

        out = io.BytesIO()
        pdf = Canvas(out)
        for r in reports or [{"Sessions": 0}]:
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(42, 786, "StreamPilot   /   Session report")
            pdf.setFont("Helvetica", 11)
            for i, (key, val) in enumerate(r.items()):
                pdf.drawString(42, 743 - i * 22, f"{key}   {val}"[:90])
            pdf.showPage()
        pdf.save()
        data = out.getvalue()
    elif fmt != "json":
        raise HTTPException(404)
    return Response(
        data,
        headers={"Content-Disposition": 'attachment; filename="sessions.' + fmt + '"'},
    )


@app.post("/api/{action}")
def command(action: str, b: dict):
    try:
        if S.kind and action in (
            "preset",
            "capture",
            "setup",
            "verify",
            "avatar",
            "youtube",
        ):
            raise ValueError("End the active session first")
        if action == "save":
            S.configure(b)
        elif action in ("preview", "record"):
            S.start(action)
        elif action in ("broadcast", "schedule"):
            if b.get("approve") != "GO LIVE" or b.get("config") != S.c:
                raise ValueError("Review the current settings and type GO LIVE")
            if action == "broadcast":
                S.start(action)
            else:
                S.schedule(b["at"], b["repeat"])
        elif action == "cancel":
            db("delete from jobs where id=?", (b["id"],))
        elif action == "pause":
            S.paused = not S.paused
            if S.paused:
                S.clear()
        elif action == "mute":
            S.muted = not S.muted
        elif action == "skip":
            S.clear()
        elif action == "stop":
            S.stop()
        elif action == "panic":
            db("delete from jobs")
            S.stop("EMERGENCY_STOP")
        elif action == "scene":
            S.change(b["name"])
        elif action == "chat":
            S.chat("Studio test", b["text"], True)
        elif action in ("speak", "vision", "generate"):
            if not S.kind:
                raise ValueError("Start a rehearsal first")
            if action == "speak" and not safe(b["text"]):
                raise ValueError("Check message length and content")
            S.queue.appendleft(
                (
                    {"speak": "script", "vision": "vision", "generate": "topic"}[
                        action
                    ],
                    b.get("text", ""),
                )
            )
        elif action == "plan":
            c = Config(**b).model_dump()
            return {
                "text": generate(
                    c,
                    "Write a short opening and three engaging discussion prompts, one per line.",
                )
            }
        elif action == "transcribe":
            return {"text": transcribe(base64.b64decode(b["data"]))}
        elif action == "avatar":
            from PIL import Image

            im = Image.open(io.BytesIO(base64.b64decode(b["data"])))
            if im.width * im.height > 8000000:
                raise ValueError("Image too large")
            im.thumbnail((900, 900))
            im.convert("RGBA").save(HOME / "avatar.png")
        elif action == "remember":
            if not safe(b["text"]):
                raise ValueError("Invalid note")
            db("insert into memory values(?,?)", (uuid.uuid4().hex, b["text"]))
        elif action == "forget":
            db("delete from memory where id=?", (b["id"],))
        elif action == "credentials":
            if S.kind or S.output:
                raise ValueError("End the session first")
            for k, v in b.items():
                if k in ("obs", "kick", "kickkey", "kickserver") and v:
                    save_secret(k, v.strip())
            S.log("Saved in system credential store")
        elif action == "youtube":
            connect_youtube()
            S.log("YouTube authorization saved")
        elif action == "obs":
            S.checkobs()
            S.log("OBS connected")
        elif action == "setup":
            o = S.checkobs()
            provision(o, "http://127.0.0.1:8000/?overlay=1&key=" + S.token)
            S.log("OBS scenes configured")
        elif action == "preset":
            from .platforms import set_preset

            set_preset(S.checkobs(), S.c["preset"])
            S.checkobs()
        elif action == "capture":
            from .platforms import configure_capture

            if not S.c["screen"]:
                raise ValueError("Approve the source in Settings first")
            configure_capture(S.checkobs(), S.c["source"])
        elif action == "verify":
            p = S.validate(S.checkobs(), S.c, True)
            return {"text": "Verified " + p.label}
        elif action == "models":
            return {
                "models": [
                    m["name"]
                    for m in httpx.get(
                        "http://127.0.0.1:11434/api/tags", timeout=4, trust_env=False
                    ).json()["models"]
                ]
            }
        else:
            raise ValueError("Unknown action")
        return {"ok": True}
    except Exception as e:
        msg = friendly(e)
        S.log(msg)
        return JSONResponse({"error": msg}, 400)


app.mount(
    "/",
    StaticFiles(directory=ROOT / "frontend/dist", html=True, check_dir=False),
    name="studio",
)

# Only this separate, signature-verified application may be exposed to a webhook relay.
hook = FastAPI(docs_url=None, openapi_url=None, redoc_url=None)
seen = {}


@hook.post("/kick")
async def kick(r: Request):
    try:
        raw = await r.body()
        if len(raw) > 32768:
            raise ValueError()
        mid = r.headers["Kick-Event-Message-Id"]
        ts = r.headers["Kick-Event-Message-Timestamp"]
        if (
            abs(
                time.time()
                - datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
            )
            > 240
        ):
            raise ValueError()
        pub = serialization.load_pem_public_key((HOME / "kick.pem").read_bytes())
        pub.verify(
            base64.b64decode(r.headers["Kick-Event-Signature"]),
            mid.encode() + b"." + ts.encode() + b"." + raw,
            padding.PKCS1v15(),
            hashes.SHA256(),
        )
        for k, v in list(seen.items()):
            if v < time.time() - 500:
                del seen[k]
        if mid in seen:
            return {"duplicate": True}
        seen[mid] = time.time()
        m = json.loads(raw)
        if (
            r.headers["Kick-Event-Type"] == "chat.message.sent"
            and S.phase == "LIVE"
            and S.c["platform"] == "Kick"
            and str(m["broadcaster"]["user_id"]) == S.c["channel"]
            and str(m["sender"]["user_id"]) != S.c["channel"]
        ):
            S.chat(m["sender"]["username"], m["content"])
        return {"ok": True}
    except Exception:
        raise HTTPException(403)


if __name__ == "__main__":
    import uvicorn

    if os.getenv("SP_KICK_HOOK") == "1":
        threaded(
            lambda: uvicorn.run(hook, host="127.0.0.1", port=8091, access_log=False)
        )
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False, log_level="warning")
