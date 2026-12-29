import json, sqlite3, threading, time, uuid, secrets, shutil, os, subprocess, sys
from collections import deque
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import psutil
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
from .brain import HOME, generate, speech, safe, local_answer, ROOT
from .platforms import Platform, obs, scene, SCENES


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=800)
    title: str = Field("Inside the AI studio", min_length=1, max_length=95)
    topic: str = Field("How neural networks learn", min_length=1, max_length=350)
    persona: str = "Friendly, clear and curious. Use everyday examples."
    platform: Literal["YouTube", "Kick"] = "YouTube"
    privacy: Literal["private", "unlisted", "public"] = "private"
    channel: str = ""
    kids: bool = False
    model: str = ""
    vision: str = ""
    source: str = ""
    screen: bool = False
    language: Literal["English", "Hindi", "Hinglish"] = "English"
    voice: Literal["System", "Piper", "Flite"] = "System"
    speed: float = Field(1, ge=0.6, le=1.6)
    volume: float = Field(0.85, ge=0, le=1)
    accent: str = Field("#43ebd1", pattern="^#[0-9a-fA-F]{6}$")
    captions: bool = True
    minutes: int = Field(30, ge=1, le=240)
    mode: Literal["Manual", "Assisted", "Autonomous"] = "Assisted"
    send: bool = False
    cooldown: int = Field(12, ge=5, le=300)
    dictionary: dict[str, str] = Field(default_factory=dict, max_length=40)
    script: list[str] = Field(
        default_factory=lambda: [
            "Hello, I am Nova, your virtual AI host. Welcome to the studio!",
            "Imagine teaching a computer to recognize a cat. What clues would you give it?",
            "A network learns from examples. It compares a prediction with the correct answer, then adjusts its weights.",
            "What happens if our learning rate is too high? We may jump past a good solution.",
            "Thanks for joining me. This is Nova, signing off.",
        ],
        max_length=80,
    )
    timezone: str = "Asia/Kolkata"
    gap: int = Field(5, ge=1, le=120)
    autoScene: bool = True
    remember: bool = False
    offlineQA: bool = True
    avatar: bool = False
    launch: bool = False
    preset: Literal["Lightweight", "Balanced", "Performance"] = "Lightweight"


def db(sql, params=()):
    with sqlite3.connect(HOME / "studio.sqlite", timeout=8) as con:
        return con.execute(sql, params).fetchall()


def next_time(when, repeat, zone, now):
    d = datetime.fromtimestamp(when, ZoneInfo(zone))
    if repeat == "Once":
        return None
    while d.timestamp() <= now:
        d += timedelta(days=7 if repeat == "Weekly" else 1)
    return d.timestamp()


def fingerprint(o):
    import hashlib

    settings = o.get_stream_service_settings().stream_service_settings
    return hashlib.sha256(
        json.dumps(
            [o.get_profile_list().current_profile_name, settings], sort_keys=True
        ).encode()
    ).hexdigest()


def friendly(e):
    if type(e) is ValueError and len(str(e)) < 160:
        return str(e)
    return type(e).__name__ + " — check local setup and permissions"


class Studio:
    def __init__(self):
        db("CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT)")
        db("CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, data TEXT)")
        db(
            "CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, at REAL, repeat TEXT, config TEXT, dest TEXT)"
        )
        db("CREATE TABLE IF NOT EXISTS memory (id TEXT PRIMARY KEY, text TEXT)")
        self.c = Config(**json.loads(self.get("config", "{}"))).model_dump()
        self.lock = threading.RLock()
        self.watch = None
        self.epoch = 0
        self.phase = "IDLE"
        self.kind = ""
        self.events = deque(maxlen=55)
        self.messages = deque(maxlen=60)
        self.queue = deque(maxlen=20)
        self.history = deque(maxlen=12)
        self.busy = False
        self.clip = b""
        self.clipid = ""
        self.line = ""
        self.until = 0
        self.started = 0
        self.end = 0
        self.next = 0
        self.lastReply = 0
        self.index = 0
        self.paused = False
        self.muted = False
        self.label = "AI Host"
        self.obsInfo = {}
        self.metrics = {}
        self.viewer = None
        self.sink = 0
        self.played = ""
        self.obsOK = False
        self.platform = None
        self.output = False
        self.stopping = False
        self.closing = False
        self.token = self.get("overlay", "") or secrets.token_urlsafe(32)
        self.put("overlay", self.token)
        self.boot = time.time()
        self.measures = {}
        self.lastVision = 0
        if self.get("active", ""):
            self.output = True
            self.phase = "ERROR"
            self.log(
                "Interrupted output. Check OBS and press Emergency stop before continuing."
            )

    def get(self, k, default):
        r = db("select value from kv where key=?", (k,))
        return r[0][0] if r else default

    def put(self, k, v):
        db("insert or replace into kv values (?,?)", (k, v))

    def log(self, t):
        self.events.appendleft({"time": time.time(), "text": t})

    def configure(self, c):
        if self.kind or self.output or self.stopping:
            raise ValueError("End the session before editing its settings")
        new = Config(**c).model_dump()
        ZoneInfo(new["timezone"])
        self.c = new
        self.put("config", json.dumps(self.c))

    def clear(self):
        self.clipid = ""
        self.line = ""
        self.until = 0
        self.clip = b""
        self.played = ""

    def overlay(self):
        return dict(
            id=self.clipid,
            line=self.line,
            muted=self.muted,
            volume=self.c["volume"],
            captions=self.c["captions"],
            accent=self.c["accent"],
            scene=self.label,
            title=self.c["title"],
            avatar=self.c["avatar"],
            until=self.until,
            phase=self.phase,
            kind=self.kind,
        )

    def state(self):
        return dict(
            **self.overlay(),
            config=self.c,
            started=self.started,
            end=self.end,
            busy=self.busy,
            paused=self.paused,
            events=list(self.events),
            messages=list(self.messages),
            metrics=self.metrics,
            system=self.measures,
            obs=self.obsInfo,
            sink=time.time() - self.sink < 5,
            viewers=self.viewer,
            queued=len(self.queue),
            scenes=SCENES,
            jobs=[
                dict(
                    id=i,
                    at=a,
                    repeat=r,
                    title=json.loads(c)["title"],
                    platform=json.loads(c)["platform"],
                )
                for i, a, r, c, _ in db("select * from jobs order by at")
            ],
            reports=[
                json.loads(x[0])
                for x in db("select data from reports order by rowid desc limit 40")
            ],
            memory=[
                dict(id=i, text=t)
                for i, t in db("select * from memory order by rowid desc limit 100")
            ],
        )

    def chat(self, name, text, local=False):
        if local and self.kind in ("broadcast", "record"):
            raise ValueError("Test messages are available during local rehearsal only")
        now = time.time()
        text = " ".join(text.split())
        if (
            not isinstance(text, str)
            or not safe(text)
            or not safe(name)
            or any(
                m["text"].lower() == text.lower() and now - m["at"] < 180
                for m in self.messages
            )
        ):
            self.metrics["filtered"] = self.metrics.get("filtered", 0) + 1
            self.log("Filtered a duplicate or unsafe message")
            return
        if (
            len(self.messages) > 5
            and sum(
                1 for m in self.messages if m["name"] == name and now - m["at"] < 15
            )
            >= 3
        ):
            return
        m = dict(name=name[:35], text=text, at=now, local=local)
        self.messages.append(m)
        self.metrics["messages"] = self.metrics.get("messages", 0) + 1
        if (
            self.kind
            and self.c["mode"] != "Manual"
            and (self.c["model"] or (self.c["offlineQA"] and "?" in text))
            and len(self.queue) < 14
        ):
            self.queue.append(("reply", m))

    def change(self, label):
        if label not in SCENES:
            raise ValueError("Unknown scene")
        if (
            label in ("Screen Sharing", "Gaming Commentary", "Coding Session")
            and self.output
        ):
            if not self.c["screen"] or not self.c["source"]:
                raise ValueError("Approve and attach an OBS source first")
            sources = {
                i["sourceName"]
                for i in obs().get_scene_item_list("SP • " + label).scene_items
                if i["sceneItemEnabled"]
            }
            if sources != {"SP Nova", self.c["source"]}:
                raise ValueError("OBS scene does not match the approved capture")
        if self.output:
            scene(obs(), label)
        self.label = label
        if label in (
            "Short Break",
            "Technical Difficulties",
            "Emergency Privacy Screen",
            "Starting Soon",
            "Stream Ending",
        ):
            self.clear()

    def checkobs(self):
        if (
            self.c["launch"]
            and sys.platform == "win32"
            and not any(
                p.info["name"] == "obs64.exe" for p in psutil.process_iter(["name"])
            )
        ):
            exe = os.path.join(
                os.environ["ProgramFiles"], "obs-studio", "bin", "64bit", "obs64.exe"
            )
            subprocess.Popen([exe], cwd=os.path.dirname(exe))
            time.sleep(6)
        o = obs()
        v = o.get_video_settings()
        self.obsInfo = dict(
            version=o.get_version().obs_version,
            resolution=f"{v.output_width} × {v.output_height}",
            profile=o.get_profile_list().current_profile_name,
        )
        return o

    def validate(self, o, c, live):
        if o.get_stream_status().output_active or o.get_record_status().output_active:
            raise ValueError("Another OBS output is running")
        if o.get_scene_collection_list().current_scene_collection_name != "StreamPilot":
            raise ValueError("Select the StreamPilot scene collection")
        if time.time() - self.sink > 5:
            raise ValueError("Set up OBS scenes and wait for the Nova source heartbeat")
        if o.get_input_mute("SP Nova").input_muted:
            raise ValueError("Unmute SP Nova in OBS")
        if live:
            for name in (
                "AI Host",
                "Starting Soon",
                "Audience Q&A",
                "Stream Ending",
                "Emergency Privacy Screen",
            ):
                items = o.get_scene_item_list("SP • " + name).scene_items
                expected = (
                    "SP Privacy" if name == "Emergency Privacy Screen" else "SP Nova"
                )
                if [i["sourceName"] for i in items if i["sceneItemEnabled"]] != [
                    expected
                ]:
                    raise ValueError("Unexpected source in " + name)
            if c["platform"] == "Kick" and c["privacy"] != "public":
                raise ValueError("Kick requires explicit public visibility")
            if not c["script"] and not c["model"]:
                raise ValueError("Add a script or choose a model")
            p = Platform(c)
            self.log("Channel checked • " + p.check(o))
            return p

    def schedule(self, when, repeat):
        if repeat not in ("Once", "Daily", "Weekly"):
            raise ValueError("Invalid repeat")
        if self.kind or self.output or self.c["mode"] != "Autonomous":
            raise ValueError("Select Autonomous mode while idle")
        date = (
            datetime.fromisoformat(when)
            .replace(tzinfo=ZoneInfo(self.c["timezone"]))
            .timestamp()
        )
        if date <= time.time():
            raise ValueError("Choose a future time")
        o = self.checkobs()
        self.validate(o, self.c, True)
        db(
            "insert into jobs values(?,?,?,?,?)",
            (uuid.uuid4().hex, date, repeat, json.dumps(self.c), fingerprint(o)),
        )
        self.log("Scheduled and authorized " + self.c["title"])

    def start(self, kind, c=None, dest=None):
        with self.lock:
            if self.kind or self.output or self.stopping:
                raise ValueError("Session already active")
            if kind not in ("preview", "record", "broadcast"):
                raise ValueError("Invalid session type")
            self.epoch += 1
            epoch = self.epoch
            self.kind = kind
            self.phase = "PREPARING"
            self.scheduled = bool(dest)
            if c:
                self.c = c
            self.started = time.time()
            self.end = self.started + 60 * self.c["minutes"]
            self.metrics = {"messages": 0, "answered": 0, "clips": 0, "filtered": 0}
            self.closing = self.busy = self.muted = self.paused = False
            self.queue.clear()
            self.clear()
            self.history.clear()
            self.index = 0
            self.next = time.time()
            self.label = "AI Host"
            self.viewer = None
            self.platform = None
            self.messages.clear()
            self.log("Preparing " + kind)
        if kind == "preview":
            self.phase = "PREVIEW"
            return

        def prepare():
            try:
                o = self.checkobs()
                p = self.validate(o, self.c, kind == "broadcast")
                if dest and fingerprint(o) != dest:
                    raise ValueError("Scheduled OBS destination changed")
                mark = fingerprint(o)
                if epoch != self.epoch:
                    return
                if kind == "broadcast":
                    speech("Sound check.", self.c)
                    if epoch != self.epoch:
                        return
                self.phase = "READY"
                if p:
                    p.prepare()
                if epoch != self.epoch:
                    return
                scene(o, "Starting Soon")
                with self.lock:
                    if epoch != self.epoch:
                        return
                    if fingerprint(o) != mark:
                        raise ValueError("OBS destination changed")
                    self.platform = p
                    self.phase = "STARTING"
                    self.label = "Starting Soon"
                    self.output = True
                    self.put("active", kind)
                    self.watch = HOME / ("guard-" + uuid.uuid4().hex)
                    self.watch.touch()
                    subprocess.Popen(
                        [
                            sys.executable,
                            "-m",
                            "backend.watchdog",
                            str(os.getpid()),
                            self.watch.name,
                            kind,
                            str(self.end),
                        ],
                        cwd=ROOT,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    if p:
                        o.start_stream()
                    else:
                        o.start_record()
                for _ in range(24):
                    if epoch != self.epoch:
                        return
                    time.sleep(2)
                    active = (
                        o.get_stream_status().output_active
                        if p
                        else o.get_record_status().output_active
                    )
                    if active and (not p or p.status()[0]):
                        if epoch != self.epoch:
                            return
                        self.change("AI Host")
                        self.phase = "LIVE" if p else "RECORDING"
                        self.log("Confirmed " + self.phase)
                        return
                raise ValueError("No platform or recorder confirmation")
            except Exception as e:
                if epoch == self.epoch:
                    self.log(friendly(e))
                    self.stop("ERROR")

        threaded(prepare)

    def stop(self, reason="COMPLETED"):
        with self.lock:
            if self.stopping:
                return
            self.stopping = True
            self.epoch += 1
            self.clear()
            self.busy = False
            self.queue.clear()
            self.muted = True
            self.label = (
                "Emergency Privacy Screen" if reason != "COMPLETED" else "Stream Ending"
            )
            kind = self.kind or self.get("active", "")
            p = self.platform
            self.phase = "STOPPING"
            self.kind = ""

        def finish():
            failed = False
            if self.output:
                try:
                    o = obs()
                    try:
                        scene(o, self.label)
                    except Exception:
                        pass
                    stream = kind == "broadcast"
                    status = o.get_stream_status if stream else o.get_record_status
                    if status().output_active:
                        (o.stop_stream if stream else o.stop_record)()
                    for _ in range(12):
                        if not status().output_active:
                            break
                        time.sleep(0.5)
                    if status().output_active:
                        raise RuntimeError()
                    self.output = False
                    self.put("active", "")
                    if self.watch:
                        self.watch.unlink(missing_ok=True)
                        self.watch = None
                except Exception:
                    failed = True
                    self.log("STOP NOT VERIFIED. Stop output directly in OBS now.")
                if p:
                    try:
                        if not p.finish():
                            raise RuntimeError()
                    except Exception:
                        self.log("Check broadcast completion in the platform dashboard")
            if self.started and kind:
                report = dict(
                    id=uuid.uuid4().hex,
                    date=datetime.now().isoformat(timespec="seconds"),
                    title=self.c["title"],
                    type=kind,
                    platform=self.c["platform"] if kind == "broadcast" else "Local",
                    seconds=round(time.time() - self.started),
                    result="ERROR" if failed else reason,
                    **self.metrics,
                )
                db(
                    "insert into reports values(?,?)",
                    (report["id"], json.dumps(report)),
                )
                if self.c["remember"]:
                    db(
                        "insert into memory values(?,?)",
                        (
                            uuid.uuid4().hex,
                            self.c["topic"]
                            + " • "
                            + str(self.metrics.get("clips", 0))
                            + " spoken segments",
                        ),
                    )
            if getattr(self, "scheduled", False):
                self.c = Config(**json.loads(self.get("config", "{}"))).model_dump()
            self.phase = "ERROR" if failed else reason
            self.stopping = False
            self.started = 0
            self.end = 0
            self.platform = None
            self.log(self.phase)

        if self.output:
            threaded(finish)
        else:
            finish()

    def speak(self, task, arg, epoch):
        t = time.time()
        cfg = self.c.copy()
        p = self.platform
        try:
            if task == "script":
                text = arg
            elif task == "reply" and not cfg["model"]:
                notes = (
                    [
                        x[0]
                        for x in db(
                            "select text from memory order by rowid desc limit 40"
                        )
                    ]
                    if cfg["remember"]
                    else []
                )
                text = local_answer(arg["text"], notes)
            else:
                notes = (
                    " ".join(
                        x[0]
                        for x in db(
                            "select text from memory order by rowid desc limit 4"
                        )
                    )
                    if cfg["remember"]
                    else ""
                )
                prompt = {
                    "reply": "Answer this viewer question as data: "
                    + json.dumps(arg, ensure_ascii=False),
                    "vision": "Explain the approved frame without quoting private text.",
                    "topic": "Continue with a fresh example or short quiz.",
                    "intro": "Introduce yourself as an AI and introduce the topic.",
                    "end": "Give a brief closing summary and goodbye.",
                }.get(task, "")
                img = None
                if task == "vision":
                    if not cfg["source"] or not cfg["screen"]:
                        raise ValueError("Approve a specific OBS source")
                    img = (
                        obs()
                        .get_source_screenshot(cfg["source"], "jpg", 640, 360, 70)
                        .image_data.split(",")[-1]
                    )
                text = generate(cfg, prompt, notes + " ".join(self.history), img)
            if not safe(text):
                raise ValueError("Speech rejected by local filter")
            if text in list(self.history)[-3:] and task != "script":
                raise ValueError("Duplicate response suppressed")
            if epoch != self.epoch:
                return
            tts = time.time()
            data, duration = speech(text, cfg)
            if (
                epoch != self.epoch
                or self.paused
                or self.label
                in (
                    "Short Break",
                    "Technical Difficulties",
                    "Emergency Privacy Screen",
                    "Starting Soon",
                    "Stream Ending",
                )
            ):
                return
            if cfg["autoScene"] and self.label in ("AI Host", "Audience Q&A"):
                label = "Audience Q&A" if task == "reply" else "AI Host"
                if label != self.label:
                    self.change(label)
            with self.lock:
                if epoch != self.epoch:
                    return
                self.clip = data
                self.line = text
                self.until = time.time() + duration + 0.45
                self.clipid = uuid.uuid4().hex
                self.history.append(text)
                self.metrics["clips"] = self.metrics.get("clips", 0) + 1
                self.metrics["tts_ms"] = round((time.time() - tts) * 1000)
                self.metrics["latency_ms"] = round((time.time() - t) * 1000)
                self.next = self.until + cfg["gap"]
                self.log("Nova • " + text)
                if task == "reply":
                    self.metrics["answered"] += 1
                    self.lastReply = time.time()
                    self.metrics["response_ms"] = round(
                        (time.time() - arg["at"]) * 1000
                    )
            if (
                task == "reply"
                and cfg["send"]
                and p
                and not arg["local"]
                and epoch == self.epoch
            ):
                p.reply(text)
        except Exception as e:
            if epoch == self.epoch:
                self.log(friendly(e))
                self.next = time.time() + 12
                if task in ("topic", "intro") and self.index < len(cfg["script"]):
                    self.queue.appendleft(("script", cfg["script"][self.index]))
                    self.index += 1
                elif self.output and task != "reply":
                    self.log("Speech unavailable. Ending safely.")
                    self.stop("ERROR")
        finally:
            if epoch == self.epoch:
                self.busy = False

    def tick(self):
        now = time.time()
        if (
            self.watch
            and self.watch.exists()
            and self.kind
            and now - self.watch.stat().st_mtime > 2
        ):
            self.watch.touch(exist_ok=True)
        for i, at, r, c, dest in db("select * from jobs where at<=?", (now,)):
            cfg = json.loads(c)
            n = next_time(at, r, cfg["timezone"], now)
            if n:
                db("update jobs set at=? where id=?", (n, i))
            else:
                db("delete from jobs where id=?", (i,))
            if (
                at < self.boot
                or now - at > 25
                or self.kind
                or self.output
                or self.stopping
            ):
                self.log("Missed or overlapping slot skipped")
                continue
            self.start("broadcast", cfg, dest)
        if self.kind and now >= self.end:
            self.stop()
            return
        if self.output and self.kind and now - self.sink > 12:
            self.log("OBS overlay lost")
            self.stop("ERROR")
            return
        if self.clipid and now > self.until:
            if self.output and self.played != self.clipid and not self.muted:
                self.log("No audio playback acknowledgement")
                self.stop("ERROR")
                return
            self.clear()
        if self.label in (
            "Short Break",
            "Technical Difficulties",
            "Emergency Privacy Screen",
            "Starting Soon",
            "Stream Ending",
        ):
            return
        if (
            self.phase not in ("PREVIEW", "RECORDING", "LIVE")
            or self.paused
            or self.busy
            or self.clipid
        ):
            return
        task = None
        if self.end - now < 14 and not self.closing and self.c["mode"] != "Manual":
            self.closing = True
            task = (
                ("end", "")
                if self.c["model"]
                else ("script", "Thank you for joining this AI broadcast. Goodbye!")
            )
        elif self.closing:
            return
        elif self.queue:
            eligible = [
                m
                for m in self.queue
                if m[0] != "reply" or now - self.lastReply >= self.c["cooldown"]
            ]
            if eligible:
                task = max(
                    eligible, key=lambda x: x[0] == "reply" and "?" in x[1]["text"]
                )
                self.queue.remove(task)
        elif self.c["mode"] != "Manual" and now >= self.next:
            if (
                self.measures.get("ram", 0) < 86
                and self.c["screen"]
                and self.c["vision"]
                and now - self.lastVision > 45
                and self.index > 0
            ):
                task = ("vision", "")
                self.lastVision = now
            elif self.index < len(self.c["script"]):
                task = ("script", self.c["script"][self.index])
                self.index += 1
            elif self.c["model"]:
                task = ("topic" if self.index else "intro", "")
                self.index += 1
            elif self.output:
                self.stop()
                return
        if task:
            self.busy = True
            threaded(self.speak, *task, self.epoch)

    def monitor(self):
        fails = 0
        last = 0
        before = None
        while True:
            time.sleep(2)
            vm = psutil.virtual_memory()
            self.measures = dict(
                cpu=psutil.cpu_percent(),
                ram=vm.percent,
                total=round(vm.total / 2**30, 1),
                ffmpeg=bool(shutil.which("ffmpeg")),
            )
            if shutil.which("nvidia-smi"):
                try:
                    self.measures["gpu"] = subprocess.check_output(
                        [
                            "nvidia-smi",
                            "--query-gpu=name,memory.total,utilization.gpu",
                            "--format=csv,noheader",
                        ],
                        timeout=2,
                        text=True,
                    ).strip()
                except Exception:
                    pass
            if self.phase not in ("LIVE", "RECORDING", "RECONNECTING"):
                fails = 0
                before = None
                continue
            epoch = self.epoch
            p = self.platform
            try:
                o = obs()
                s = o.get_stream_status() if p else o.get_record_status()
                if epoch != self.epoch:
                    continue
                if not s.output_active:
                    raise RuntimeError()
                if (
                    p
                    and o.get_current_program_scene().current_program_scene_name
                    not in ["SP • " + n for n in SCENES]
                ):
                    self.log("Unapproved scene. Ending output.")
                    self.stop("ERROR")
                    continue
                now = time.time()
                if before:
                    self.metrics["kbps"] = max(
                        0,
                        round(
                            (s.output_bytes - before[0]) * 8 / 1000 / (now - before[1])
                        ),
                    )
                before = (s.output_bytes, now)
                self.metrics["dropped"] = getattr(s, "output_skipped_frames", 0)
                if p:
                    if getattr(s, "output_reconnecting", False):
                        raise RuntimeError()
                    if now - last > 18:
                        live, count = p.status()
                        if epoch != self.epoch:
                            continue
                        if not live:
                            raise RuntimeError()
                        last = now
                        self.viewer = count
                        if count is not None:
                            self.metrics["peak"] = max(
                                self.metrics.get("peak", 0), int(count)
                            )
                    try:
                        for name, txt in p.chat():
                            if epoch == self.epoch:
                                self.chat(name, txt)
                    except Exception:
                        p.next_poll = now + 60
                        self.log("Chat unavailable. Retrying in one minute.")
                if epoch == self.epoch:
                    self.phase = "LIVE" if p else "RECORDING"
                    fails = 0
            except Exception:
                if epoch != self.epoch:
                    continue
                fails += 1
                self.phase = "RECONNECTING"
                self.log("Output health check failed")
                if fails >= 4:
                    self.stop("ERROR")
                else:
                    time.sleep(2**fails)

    def loop(self):
        while True:
            try:
                self.tick()
            except Exception as e:
                self.log(friendly(e))
                time.sleep(1)
            time.sleep(0.18)


def threaded(fn, *args):
    thread = threading.Thread(target=fn, args=args, daemon=True)
    thread.start()
    return thread
