import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Radio,
  MonitorPlay,
  AudioLines,
  Bot,
  CalendarDays,
  ChartNoAxesCombined,
  Settings2,
  Plug,
  MessagesSquare,
  Send,
  Pause,
  Play,
  Volume2,
  VolumeOff,
  CircleStop,
  Mic,
  Film,
  Maximize,
  Clapperboard,
  Brain,
  ChevronRight,
  Check,
  AlertTriangle,
  ShieldCheck,
  Power,
  Square,
  Disc,
  Clock3,
  Activity,
  Plus,
  Download,
  X,
  Video,
  ChevronDown,
} from "lucide-react";
import "@fontsource-variable/inter";
import { paint, Player, overlay } from "./host";
import "./style.css";
const params = new URLSearchParams(location.search);
const tabs = [
  "Live studio",
  "Host & voice",
  "Content planner",
  "Schedule",
  "Analytics",
  "Memory",
  "Connections",
  "Settings",
];
const icons = [
  MonitorPlay,
  Bot,
  Clapperboard,
  CalendarDays,
  ChartNoAxesCombined,
  Brain,
  Plug,
  Settings2,
];
const player = new Player();
const stamp = (x: number) =>
  new Date(x * 1000).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
const duration = (n: number) =>
  new Date(Math.max(0, n) * 1000).toISOString().slice(11, 19);
const data64 = (f: Blob) =>
  new Promise<string>((resolve) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1]);
    r.readAsDataURL(f);
  });
async function api(path: string, b: any = {}) {
  const r = await fetch("/api/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Studio": "1" },
    body: JSON.stringify(b),
  });
  const a = await r.json();
  if (!r.ok) throw Error(a.error || "Request failed");
  return a;
}
function App() {
  const [s, set] = useState<any>(null),
    [tab, nav] = useState(0),
    [form, edit] = useState<any>(null),
    [err, notice] = useState(""),
    [msg, setMsg] = useState(""),
    [pane, switchPane] = useState("Chat"),
    [talk, update] = useState(""),
    [at, date] = useState(""),
    [rep, repeat] = useState("Once"),
    [popup, modal] = useState(""),
    [accept, confirm] = useState(""),
    [creds, credentials] = useState<any>({}),
    [recording, rec] = useState(false),
    [meter, level] = useState(0),
    [list, models] = useState([]),
    [search, find] = useState(""),
    [dict, words] = useState(""),
    [busy, wait] = useState(false),
    [dark, theme] = useState(localStorage.theme === "dark"),
    [mic, setMic] = useState<MediaRecorder>(null);
  const canvas = useRef<HTMLCanvasElement>(null),
    live = useRef<any>(null),
    recorder = useRef<MediaRecorder>(null),
    timer = useRef<any>(null),
    messages = useRef<HTMLDivElement>(null);
  function toast(x) {
    notice(x);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => notice(""), 6500);
  }
  async function pull() {
    const r = await fetch("/api/state");
    const a = await r.json();
    live.current = a;
    set(a);
    if (a.kind)
      player
        .sync({ ...a, monitorOnly: a.kind !== "preview" })
        .catch(() => toast("Audio unavailable. Check the sound device."));
    else if (player.id) player.sync({ ...a, id: "" });
    if (a.kind !== "preview" && recorder.current?.state === "recording")
      recorder.current.stop();
    return a;
  }
  useEffect(() => {
    let stop = false,
      last = 0,
      an = 0,
      frames = 0;
    const loop = async () => {
      try {
        await pull();
      } catch {
        if (!stop) notice("Studio service disconnected. Check OBS directly.");
      }
      if (!stop) setTimeout(loop, 300);
    };
    loop();
    const draw = (t) => {
      if (t - last >= 32 && canvas.current && live.current) {
        const a = player.level();
        paint(
          canvas.current,
          { ...live.current, progress: player.progress() },
          t / 1000,
          a,
        );
        last = t;
        if (frames++ % 4 === 0) level(a);
      }
      an = requestAnimationFrame(draw);
    };
    an = requestAnimationFrame(draw);
    return () => {
      stop = true;
      cancelAnimationFrame(an);
    };
  }, []);
  useEffect(() => {
    if (s && !form) {
      edit(s.config);
      words(
        Object.entries(s.config.dictionary)
          .map(([k, v]) => k + "=" + v)
          .join("\n"),
      );
    }
  }, [s]);
  useEffect(() => {
    if (messages.current)
      messages.current.scrollTop = messages.current.scrollHeight;
  }, [s?.messages?.length, pane]);
  if (!s || !form)
    return <div className="loading">{err || "Connecting to StreamPilot…"}</div>;
  const active = !!s.kind,
    c = s.config,
    preview = s.kind === "preview",
    dirty = JSON.stringify(form) !== JSON.stringify(c);
  const setField = (key, v) => edit((old) => ({ ...old, [key]: v }));
  async function act(name, b: any = {}) {
    try {
      if (name === "preview" || name === "record" || name === "broadcast") {
        await player.init();
        if (dirty) return toast("Save your changes first.");
      }
      const a = await api(name, b);
      await pull();
      if (a.text) toast(a.text);
      return a;
    } catch (e) {
      toast(e.message);
      return null;
    }
  }
  async function save() {
    const dictionary = Object.fromEntries(
      dict
        .split("\n")
        .filter((x) => x.includes("=") && x.indexOf("=") > 0)
        .map((x) => x.split("=").map((v) => v.trim())),
    );
    if (
      await act("save", {
        ...form,
        dictionary,
        script: form.script.map((x) => x.trim()).filter(Boolean),
      })
    ) {
      const a = await pull();
      edit(a.config);
      toast("Settings saved");
    }
  }
  function change(i) {
    if (i !== tab) {
      nav(i);
      if (!dirty) edit(s.config);
    }
  }
  function ask(name) {
    if (dirty) return toast("Save your changes before authorizing.");
    confirm("");
    modal(name);
  }
  async function run() {
    wait(true);
    const a = await act(popup, { approve: accept, config: c, at, repeat: rep });
    wait(false);
    if (a) {
      modal("");
      if (popup === "broadcast") nav(0);
      else toast("Schedule saved");
    }
  }
  async function capture() {
    if (recording) {
      recorder.current.stop();
      return;
    }
    try {
      const stream = canvas.current.captureStream(30);
      stream.addTrack(player.bus.stream.getAudioTracks()[0]);
      const r = (recorder.current = new MediaRecorder(stream, {
        mimeType: "video/webm;codecs=vp8,opus",
        videoBitsPerSecond: 3500000,
      }));
      const chunks = [];
      r.ondataavailable = (e) => chunks.push(e.data);
      r.onstop = () => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob(chunks, { type: "video/webm" }));
        a.download = "Nova-" + Date.now() + ".webm";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 60000);
        stream.getVideoTracks().forEach((t) => t.stop());
        rec(false);
      };
      r.start(500);
      rec(true);
    } catch (e) {
      toast("Use Chrome or Edge to record a rehearsal.");
    }
  }
  async function listen() {
    if (mic) {
      mic.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const r = new MediaRecorder(stream);
      setMic(r);
      r.ondataavailable = async (e) => {
        stream.getTracks().forEach((t) => t.stop());
        setMic(null);
        const a = await act("transcribe", { data: await data64(e.data) });
        if (a) update(a.text);
      };
      r.start();
      setTimeout(() => {
        if (r.state === "recording") r.stop();
      }, 15000);
    } catch {
      toast("Microphone access unavailable");
    }
  }
  const field = (label, key, options: any = null, type = "text") => (
    <label>
      {label}
      {options ? (
        <select
          value={form[key]}
          onChange={(e) => setField(key, e.target.value)}
        >
          {options.map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      ) : type === "area" ? (
        <textarea
          rows={3}
          value={form[key]}
          onChange={(e) => setField(key, e.target.value)}
        />
      ) : (
        <input
          type={type}
          value={form[key]}
          onChange={(e) =>
            setField(key, type === "number" ? +e.target.value : e.target.value)
          }
        />
      )}
    </label>
  );
  const toggle = (label, key) => (
    <label className="check">
      <input
        type="checkbox"
        checked={form[key]}
        onChange={(e) => setField(key, e.target.checked)}
      />
      {label}
    </label>
  );
  const saveBtn = (
    <button className="primary" disabled={active} onClick={save}>
      <Check />
      Save settings
    </button>
  );
  const status =
    s.phase === "IDLE" ? "Offline" : s.phase.replaceAll("_", " ").toLowerCase();
  const links = (names) =>
    names.map((i) => {
      const I = icons[i];
      return (
        <button
          key={i}
          className={tab === i ? "selected" : ""}
          onClick={() => change(i)}
        >
          <I />
          {tabs[i]}
        </button>
      );
    });
  const exports = (
    <div className="row">
      {["csv", "json", "pdf"].map((v) => (
        <a className="btn" key={v} href={"/api/export/" + v}>
          <Download />
          {v.toUpperCase()}
        </a>
      ))}
    </div>
  );
  return (
    <div className={"app " + (dark ? "dark" : "")}>
      <aside>
        <div className="logo">
          <span>
            <AudioLines />
          </span>
          StreamPilot
        </div>
        <nav>
          {links([0, 1, 2, 3])}
          <hr />
          {links([4, 5])}
          <hr />
          {links([6, 7])}
        </nav>
        <div className="foot">
          <div className="row">
            <i className="dot green" />
            Local engine
          </div>
          <small>
            CPU {s.system.cpu ?? "–"}% · RAM {s.system.ram ?? "–"}%
          </small>
        </div>
      </aside>
      <main>
        <header>
          <div>
            <h1>{tabs[tab]}</h1>
            <span className={"status " + (active ? "on" : "")}>
              <i className="dot" />
              {status}
            </span>
          </div>
          <div className="row">
            <button
              className="panic"
              title="Stop outputs and cancel schedules"
              onClick={() => act("panic")}
            >
              <CircleStop />
              Emergency stop
            </button>
            {active ? (
              <button className="stop" onClick={() => act("stop")}>
                <Square />
                End session
              </button>
            ) : (
              <button className="primary" onClick={() => ask("broadcast")}>
                <Radio />
                Go live
              </button>
            )}
          </div>
        </header>
        <section hidden={tab !== 0} className="studio">
          <div className="left">
            <article className="preview">
              <div className="top">
                <h2>
                  <Video />
                  Program preview
                </h2>
                <button className="flat" onClick={() => change(6)}>
                  {c.platform}
                  <ChevronDown />
                </button>
              </div>
              <div className="screen">
                <canvas width="1280" height="720" ref={canvas} />
                <span className="time">
                  <i className={"dot " + (active ? "green" : "")} />
                  {s.started
                    ? duration(Date.now() / 1000 - s.started)
                    : "00:00:00"}
                </span>
                <button
                  className="expand"
                  aria-label="Full screen"
                  onClick={() => canvas.current.requestFullscreen()}
                >
                  <Maximize />
                </button>
              </div>
              <div className="toolbar">
                {!active ? (
                  <button className="primary" onClick={() => act("preview")}>
                    <Play />
                    Start rehearsal
                  </button>
                ) : (
                  <button className="primary" onClick={() => act("pause")}>
                    {s.paused ? <Play /> : <Pause />}
                    {s.paused ? "Resume host" : "Pause host"}
                  </button>
                )}
                <button
                  className="icon"
                  title="Mute or unmute"
                  onClick={() => act("mute")}
                >
                  {s.muted ? <VolumeOff /> : <Volume2 />}
                </button>
                <div className="bars">
                  {Array.from({ length: 21 }, (_, i) => (
                    <b
                      key={i}
                      style={{
                        height: 8 + (i % 4) * 3,
                        background:
                          i < meter * 21 ? "var(--accent)" : undefined,
                      }}
                    />
                  ))}
                </div>
                {preview ? (
                  <button onClick={capture}>
                    <Disc color="#ef4444" />
                    {recording ? "Save clip" : "Record clip"}
                  </button>
                ) : (
                  <button disabled={active} onClick={() => act("record")}>
                    <Disc />
                    OBS record
                  </button>
                )}
              </div>
            </article>
            <article>
              <div className="top">
                <h2>
                  <AudioLines />
                  Voice console
                </h2>
                <span className="muted">
                  {s.busy
                    ? "Generating…"
                    : s.line
                      ? "Speaking"
                      : s.queued + " queued"}
                </span>
              </div>
              {s.line && <p className="transcript">{s.line}</p>}
              <div className="inline">
                <input
                  placeholder="Type a line for Nova to say…"
                  value={talk}
                  onChange={(e) => update(e.target.value)}
                />
                <button
                  className="icon"
                  title="Transcribe a microphone note"
                  onClick={listen}
                >
                  {mic ? <Square /> : <Mic />}
                </button>
                <button
                  disabled={!talk.trim() || !active}
                  onClick={async () => {
                    if (await act("speak", { text: talk })) update("");
                  }}
                >
                  Speak
                </button>
              </div>
              <div className="row gap">
                <button disabled={!active} onClick={() => act("generate")}>
                  <Bot />
                  Improvise
                </button>
                <button disabled={!s.line} onClick={() => act("skip")}>
                  Skip line
                </button>
                <button
                  disabled={!active || !c.screen}
                  onClick={() => act("vision")}
                >
                  Describe frame
                </button>
              </div>
            </article>
          </div>
          <div className="right">
            <article className="host">
              <div className="row">
                <div className="face">
                  <Bot />
                </div>
                <div>
                  <h2>Nova</h2>
                  <small>
                    {c.language} · {c.mode}
                  </small>
                </div>
                <button
                  className="icon end"
                  aria-label="Host settings"
                  onClick={() => change(1)}
                >
                  <Settings2 />
                </button>
              </div>
              <label>
                Current scene
                <select
                  value={s.scene}
                  onChange={(e) => act("scene", { name: e.target.value })}
                >
                  {s.scenes.map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
            </article>
            <article className="chat">
              <div className="tabs">
                {["Chat", "Activity"].map((x) => (
                  <button
                    key={x}
                    className={pane === x ? "picked" : ""}
                    onClick={() => switchPane(x)}
                  >
                    {x === "Chat" ? <MessagesSquare /> : <Activity />}
                    {x}
                  </button>
                ))}
              </div>
              <div ref={messages} className="feed">
                {pane === "Chat" ? (
                  s.messages.length ? (
                    s.messages.map((m, i) => (
                      <p key={i}>
                        <strong>{m.name}</strong> <small>{stamp(m.at)}</small>
                        <br />
                        {m.text}
                      </p>
                    ))
                  ) : (
                    <div className="empty">
                      <MessagesSquare />
                      <h3>No messages yet</h3>
                      <small>
                        Send a test message here.
                        <br />
                        It stays in your studio.
                      </small>
                    </div>
                  )
                ) : (
                  [...s.events].reverse().map((m, i) => (
                    <p key={i}>
                      <small>{stamp(m.time)}</small>
                      <br />
                      {m.text}
                    </p>
                  ))
                )}
              </div>
              {pane === "Chat" && (
                <form
                  className="inline"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    if (msg.trim() && (await act("chat", { text: msg })))
                      setMsg("");
                  }}
                >
                  <input
                    placeholder="Test a chat message…"
                    value={msg}
                    onChange={(e) => setMsg(e.target.value)}
                  />
                  <button
                    className="icon primary"
                    aria-label="Send test message"
                  >
                    <Send />
                  </button>
                </form>
              )}
            </article>
            <article>
              <div className="top">
                <h2>Output</h2>
                <button className="flat" onClick={() => change(6)}>
                  Configure
                  <ChevronRight />
                </button>
              </div>
              <p>
                OBS source{" "}
                <strong className="float">
                  {s.sink ? "Connected" : "Disconnected"}
                </strong>
              </p>
              <p>
                AI engine{" "}
                <strong className="float">
                  {c.model || (c.offlineQA ? "Local lesson" : "Script only")}
                </strong>
              </p>
              <p>
                Viewers <strong className="float">{s.viewers ?? "—"}</strong>
              </p>
            </article>
          </div>
        </section>
        {tab !== 0 && (
          <section className="pages">
            {active && (
              <p className="warn">
                Session settings are locked until you end this session.
              </p>
            )}
            {tab === 1 && (
              <>
                <article>
                  <h2>Host identity</h2>
                  {field("Personality", "persona", null, "area")}
                  {field("Language", "language", [
                    "English",
                    "Hindi",
                    "Hinglish",
                  ])}
                  {field("Host mode", "mode", [
                    "Manual",
                    "Assisted",
                    "Autonomous",
                  ])}
                  {field("Headphone & face color", "accent", null, "color")}
                  {toggle("Show spoken captions", "captions")}
                  <label>
                    Custom portrait (PNG or JPEG)
                    <input
                      type="file"
                      accept="image/png,image/jpeg"
                      onChange={async (e) => {
                        let f = e.target.files[0];
                        if (
                          f &&
                          f.size < 5000000 &&
                          (await act("avatar", { data: await data64(f) }))
                        )
                          setField("avatar", true);
                        else toast("Choose a valid image under 5 MB");
                      }}
                    />
                  </label>
                  {toggle(
                    "Use portrait with voice indicator instead of Nova",
                    "avatar",
                  )}
                  {saveBtn}
                </article>
                <article>
                  <h2>Speech</h2>
                  {field("Voice engine", "voice", ["System", "Piper", "Flite"])}
                  {["speed", "volume"].map((k) => (
                    <label key={k}>
                      {k} · {form[k]}
                      <input
                        type="range"
                        min={k === "speed" ? 0.6 : 0}
                        max={k === "speed" ? 1.6 : 1}
                        step=".05"
                        value={form[k]}
                        onChange={(e) => setField(k, +e.target.value)}
                      />
                    </label>
                  ))}
                  <label>
                    Pronunciation · one word=replacement per line
                    <textarea
                      rows={4}
                      value={dict}
                      onChange={(e) => words(e.target.value)}
                      placeholder="GPU=G P U"
                    />
                  </label>
                  <p>
                    System uses Windows installed voices. For Piper, place your
                    licensed voice.onnx and voice.onnx.json inside
                    ~/.streampilot.
                  </p>
                  {saveBtn}
                </article>
              </>
            )}
            {tab === 2 && (
              <>
                <article>
                  <h2>Episode outline</h2>
                  {field("Stream title", "title")}
                  {field("Topic", "topic", null, "area")}
                  {field(
                    "Duration in minutes (1–240)",
                    "minutes",
                    null,
                    "number",
                  )}
                  {field(
                    "Pause between lines in seconds",
                    "gap",
                    null,
                    "number",
                  )}
                  <button
                    onClick={async () => {
                      let a = await act("plan", form);
                      if (a)
                        setField("script", a.text.split("\n").filter(Boolean));
                    }}
                  >
                    <Bot />
                    Draft with Ollama
                  </button>
                </article>
                <article>
                  <h2>Run of show</h2>
                  <label>
                    One spoken segment per line
                    <textarea
                      rows={14}
                      value={form.script.join("\n")}
                      onChange={(e) =>
                        setField("script", e.target.value.split("\n"))
                      }
                    />
                  </label>
                  <p>
                    Assisted and autonomous modes play the script, then continue
                    with the selected model. Without a model, OBS output stops
                    at the end of the script.
                  </p>
                  {saveBtn}
                </article>
              </>
            )}
            {tab === 3 && (
              <>
                <article>
                  <h2>Schedule a broadcast</h2>
                  <p>
                    {c.title} · {c.platform} · {c.privacy} · {c.minutes} min
                  </p>
                  <label>
                    Start in {c.timezone}
                    <input
                      type="datetime-local"
                      value={at}
                      onChange={(e) => date(e.target.value)}
                    />
                  </label>
                  <label>
                    Repeat
                    <select
                      value={rep}
                      onChange={(e) => repeat(e.target.value)}
                    >
                      {["Once", "Daily", "Weekly"].map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </label>
                  <p>
                    Requires Autonomous mode, running studio, OBS and a verified
                    channel. Missed sessions are skipped.
                  </p>
                  <button
                    className="primary"
                    disabled={!at || active}
                    onClick={() => ask("schedule")}
                  >
                    Review schedule
                  </button>
                </article>
                <article>
                  <h2>Upcoming sessions</h2>
                  {!s.jobs.length && <p>Nothing scheduled.</p>}
                  {s.jobs.map((j) => (
                    <p key={j.id}>
                      {j.title} · {j.platform}
                      <br />
                      {new Date(j.at * 1000).toLocaleString()} · {j.repeat}{" "}
                      <button onClick={() => act("cancel", j)}>Cancel</button>
                    </p>
                  ))}
                </article>
              </>
            )}
            {tab === 4 && (
              <>
                <article>
                  <h2>Session metrics</h2>
                  {Object.entries({ ...s.system, ...s.metrics }).map(
                    ([k, v]) => (
                      <p key={k}>
                        {k}
                        <strong className="float">{String(v)}</strong>
                      </p>
                    ),
                  )}
                </article>
                <article>
                  <h2>Session reports</h2>
                  {exports}
                  {!s.reports.length && (
                    <p>End a rehearsal to generate a report.</p>
                  )}
                  {s.reports.map((r) => (
                    <details key={r.id}>
                      <summary>
                        {r.title} · {duration(r.seconds)}
                      </summary>
                      <pre>{JSON.stringify(r, null, 2)}</pre>
                    </details>
                  ))}
                </article>
              </>
            )}
            {tab === 5 && (
              <article>
                <h2>Host memory</h2>
                {toggle(
                  "Use saved notes and retain topic summaries",
                  "remember",
                )}
                {saveBtn}
                <p>
                  Keep notes free of personal information. Local chat messages
                  are not stored in this database.
                </p>
                <form
                  className="inline"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    let t = e.currentTarget;
                    if (
                      await act("remember", {
                        text: new FormData(t).get("text"),
                      })
                    )
                      t.reset();
                  }}
                >
                  <input name="text" placeholder="Add an approved note" />
                  <button>
                    <Plus />
                    Add
                  </button>
                </form>
                <input
                  className="gap"
                  placeholder="Search notes"
                  value={search}
                  onChange={(e) => find(e.target.value)}
                />
                {s.memory
                  .filter((m) =>
                    m.text.toLowerCase().includes(search.toLowerCase()),
                  )
                  .map((m) => (
                    <p key={m.id}>
                      {m.text}{" "}
                      <button onClick={() => act("forget", m)}>Delete</button>
                    </p>
                  ))}
                <a
                  download="notes.json"
                  href={
                    "data:application/json;charset=utf-8," +
                    encodeURIComponent(JSON.stringify(s.memory))
                  }
                >
                  Export notes
                </a>
              </article>
            )}
            {tab === 6 && (
              <>
                <article>
                  <h2>OBS Studio</h2>
                  <p>
                    Enable WebSocket on port 4455. Create a dedicated scene
                    collection named StreamPilot. Disable global mic and desktop
                    audio.
                  </p>
                  {[
                    "obs",
                    ...(form.platform === "Kick"
                      ? ["kick", "kickserver", "kickkey"]
                      : []),
                  ].map((k) => (
                    <label key={k}>
                      {
                        {
                          obs: "OBS password",
                          kick: "Kick OAuth access token",
                          kickserver: "Kick server URL",
                          kickkey: "Kick stream key",
                        }[k]
                      }
                      <input
                        type="password"
                        autoComplete="off"
                        value={creds[k] || ""}
                        onChange={(e) =>
                          credentials({ ...creds, [k]: e.target.value })
                        }
                      />
                    </label>
                  ))}
                  <button
                    onClick={async () => {
                      if (await act("credentials", creds)) {
                        credentials({});
                        toast("Credentials saved");
                      }
                    }}
                  >
                    Save credentials
                  </button>
                  <div className="row gap">
                    <button onClick={() => act("obs")}>Check OBS</button>
                    <button disabled={active} onClick={() => act("setup")}>
                      Install scenes
                    </button>
                  </div>
                  <p>
                    {s.obs.version
                      ? "OBS " +
                        s.obs.version +
                        " · " +
                        s.obs.resolution +
                        " · " +
                        s.obs.profile
                      : "No OBS check yet"}
                  </p>
                  <p>Source heartbeat · {s.sink ? "Connected" : "Waiting"}</p>
                  {field("OBS video preset", "preset", [
                    "Lightweight",
                    "Balanced",
                    "Performance",
                  ])}
                  <p>
                    720p30 / 1080p30 / 1080p60. Test upload speed and set the
                    encoder and bitrate in OBS first.
                  </p>
                  <div className="row">
                    {saveBtn}
                    <button
                      disabled={active || dirty}
                      onClick={async () => {
                        if (await act("preset"))
                          toast("Output dimensions applied");
                      }}
                    >
                      Apply to OBS
                    </button>
                  </div>
                </article>
                <article>
                  <h2>Destination</h2>
                  {field("Platform", "platform", ["YouTube", "Kick"])}
                  {field(
                    "Visibility",
                    "privacy",
                    form.platform === "Kick"
                      ? ["private", "public"]
                      : ["private", "unlisted", "public"],
                  )}
                  {field(
                    "Channel ID (Kick uses numeric broadcaster ID)",
                    "channel",
                  )}
                  {form.platform === "YouTube" ? (
                    <>
                      {toggle("Made for kids (no chat)", "kids")}
                      <p>
                        Save your Google Desktop OAuth client as
                        ~/.streampilot/google.json first.
                      </p>
                      <button onClick={() => act("youtube")}>
                        Connect YouTube
                      </button>
                    </>
                  ) : (
                    <p>
                      Kick broadcasts are public. Save a valid scoped token and
                      copy the same server and key into OBS. Set the category in
                      Kick.
                    </p>
                  )}
                  <div className="row gap">
                    {saveBtn}
                    <button
                      disabled={active || dirty}
                      onClick={async () => {
                        let a = await act("verify");
                        if (a) toast(a.text);
                      }}
                    >
                      Check channel
                    </button>
                  </div>
                </article>
              </>
            )}
            {tab === 7 && (
              <>
                <article>
                  <h2>Local intelligence</h2>
                  <button
                    onClick={async () => {
                      const a = await act("models");
                      if (a) {
                        models(a.models);
                        toast(a.models.length + " models found");
                      }
                    }}
                  >
                    Find Ollama models
                  </button>
                  <label>
                    Chat model
                    <input
                      list="models"
                      placeholder="Blank uses script only"
                      value={form.model}
                      onChange={(e) => setField("model", e.target.value)}
                    />
                  </label>
                  <datalist id="models">
                    {list.map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </datalist>
                  {field("Vision model", "vision")}
                  {field("Approved OBS source name", "source")}
                  {toggle(
                    "Allow local visual analysis of this source",
                    "screen",
                  )}
                  <button
                    disabled={active || dirty || !c.screen}
                    onClick={async () => {
                      if (await act("capture"))
                        toast("Attached to the three capture scenes");
                    }}
                  >
                    Attach source to OBS scenes
                  </button>
                  {toggle("Automatically switch to Q&A scene", "autoScene")}
                  {saveBtn}
                </article>
                <article>
                  <h2>Session preferences</h2>
                  {field("Time zone", "timezone")}
                  {field(
                    "Chat cooldown in seconds",
                    "cooldown",
                    null,
                    "number",
                  )}
                  {toggle(
                    "Answer English AI lesson questions offline",
                    "offlineQA",
                  )}
                  {toggle("Send AI replies to platform chat", "send")}
                  {toggle(
                    "Launch OBS from default Windows location if needed",
                    "launch",
                  )}
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={dark}
                      onChange={() => {
                        localStorage.theme = dark ? "light" : "dark";
                        theme(!dark);
                      }}
                    />
                    Dark mode
                  </label>
                  {saveBtn}
                </article>
              </>
            )}
          </section>
        )}
      </main>
      {popup && (
        <div className="shade">
          <article role="dialog">
            <h2>
              <Radio />
              {popup === "schedule" ? "Authorize schedule" : "Review broadcast"}
            </h2>
            <h3>{c.title}</h3>
            <p>
              {c.platform} · {c.channel || "No channel selected"} · {c.privacy}{" "}
              · {c.minutes} minutes
            </p>
            <p>
              {c.mode} · {c.language} ·{" "}
              {c.send ? "Text replies enabled" : "Voice only"}
            </p>
            {popup === "schedule" && (
              <p>
                {at} {c.timezone} · {rep}
              </p>
            )}
            <p>
              Check the actual OBS program, all audio inputs and your
              destination. Only broadcast content you have permission to share.
            </p>
            <label>
              Type GO LIVE to authorize
              <input value={accept} onChange={(e) => confirm(e.target.value)} />
            </label>
            <div className="row">
              <button onClick={() => modal("")}>Cancel</button>
              <button
                className="primary"
                disabled={busy || accept !== "GO LIVE" || !c.channel || active}
                onClick={run}
              >
                {busy ? "Checking…" : "Authorize"}
              </button>
            </div>
          </article>
        </div>
      )}
      {err && (
        <button className="toast" onClick={() => notice("")}>
          {err}
          <X />
        </button>
      )}
    </div>
  );
}
if (params.has("overlay")) overlay(params);
else createRoot(document.getElementById("root")!).render(<App />);
