// Shared renderer for the control surface, local capture and the OBS browser source.
const portrait = new Image();
let attempted = false;
export function paint(c: HTMLCanvasElement, s: any, t: number, amp: number) {
  const g = c.getContext("2d")!,
    a = s.accent || "#43ebd1";
  g.setTransform(c.width / 1280, 0, 0, c.height / 720, 0, 0);
  const grad = (x, y, X, Y, ...colors) => {
    let b = g.createLinearGradient(x, y, X, Y);
    colors.forEach((v, i) => b.addColorStop(i / (colors.length - 1), v));
    return b;
  };
  const box = (x, y, w, h, r, f) => {
    g.beginPath();
    g.roundRect(x, y, w, h, r);
    g.fillStyle = f;
    g.fill();
  };
  const oval = (x, y, w, h, col, stroke = "", width = 1, tilt = 0) => {
    g.beginPath();
    g.ellipse(x, y, w, h, tilt, 0, Math.PI * 2);
    g.fillStyle = col;
    g.fill();
    if (stroke) {
      g.strokeStyle = stroke;
      g.lineWidth = width;
      g.stroke();
    }
  };
  const text = (str, x, y, size, color = "#fff", weight = 600) => {
    g.font = weight + " " + size + "px Arial";
    g.textAlign = "center";
    g.fillStyle = color;
    g.fillText(str, x, y, 1170);
  };
  const clear = "transparent";
  g.fillStyle = grad(0, 0, 1280, 720, "#0f1533", "#1b1740", "#0b3040");
  g.fillRect(0, 0, 1280, 720);
  function glow(x, y, r, color) {
    const b = g.createRadialGradient(x, y, 1, x, y, r);
    b.addColorStop(0, color);
    b.addColorStop(1, clear);
    g.fillStyle = b;
    g.fillRect(x - r, y - r, r * 2, r * 2);
  }
  glow(350, 340, 580, "#744acb9a");
  glow(936, 350, 540, a + "66");
  for (let i = 0; i < 190; i++)
    oval(
      (i * 137.51) % 1280,
      (i * i * 4.7) % 720,
      (i % 3) + 1,
      (i % 3) + 1,
      "#ffffff" + (i % 3 ? "42" : "98"),
    );
  for (let i = 0; i < 5; i++)
    oval(
      640,
      372,
      363 + i * 63,
      310 + i * 32,
      clear,
      i == 0 ? a + "70" : "#ffffff18",
      2,
      -0.35,
    );
  for (let i = 0; i < 2; i++) {
    g.save();
    g.translate(i ? 1074 : 206, 362);
    for (let j = -9; j <= 9; j++) {
      let h =
        10 +
        Math.pow(Math.cos(j * 0.29), 2) *
          (55 + amp * 180) *
          (0.65 + 0.35 * Math.cos(t * 3 + j * 2));
      box(j * 13, -h / 2, 6, h, 4, i ? a + "ac" : "#c2a5ffc9");
    }
    g.restore();
  }
  let card = [
    "Starting Soon",
    "Short Break",
    "Technical Difficulties",
    "Emergency Privacy Screen",
    "Stream Ending",
  ].includes(s.scene);
  if (card) {
    text(s.scene, 640, 353, 61);
    text(
      s.scene == "Emergency Privacy Screen" ? "Stand by" : s.title,
      640,
      425,
      30,
      a,
    );
    return;
  }
  if (s.avatar && !attempted) {
    portrait.src = "/api/avatar";
    attempted = true;
  }
  g.save();
  if (
    ["Screen Sharing", "Coding Session", "Gaming Commentary"].includes(s.scene)
  ) {
    g.translate(1100, 325);
    g.scale(0.52, 0.52);
  } else g.translate(640, 331 + Math.sin(t * 1.9) * 7);
  if (s.avatar && portrait.naturalWidth) {
    g.drawImage(portrait, -260, -265, 520, 520);
    oval(0, 265, 62, 4 + amp * 22, a);
  } else {
    const pearl = grad(
      -166,
      -160,
      182,
      125,
      "#ffffff",
      "#e6edff",
      "#acbbdb",
      "#7579ac",
    );
    const steel = grad(-100, -30, 115, 40, "#505487", "#10162f", "#6d68a0");
    // Collar, articulated neck and pearl shoulder armor
    box(-76, 140, 152, 120, 35, steel);
    oval(0, 398, 276, 193, pearl);
    oval(0, 230, 136, 58, "#7e86b4", "#e4e5ff", 9);
    oval(0, 219, 111, 43, "#151931", a, 5);
    box(-100, 278, 200, 56, 28, "#181e42");
    text("N O V A", 0, 318, 34, a, 700);
    g.rotate(0.039 * Math.sin(t * 0.9));
    oval(0, -12, 232, 221, clear, "#141831", 29);
    oval(0, -12, 236, 222, clear, a, 5);
    for (let k of [-1, 1]) {
      box(k * 231 - 39, -69, 78, 164, 34, steel);
      box(k * 248 - 13, -49, 26, 127, 16, a);
    }
    g.shadowColor = "#060a2499";
    g.shadowBlur = 28;
    g.shadowOffsetY = 18;
    box(-224, -187, 448, 372, 165, pearl);
    g.shadowBlur = 0;
    g.shadowOffsetY = 0;
    box(
      -201,
      -140,
      402,
      272,
      118,
      grad(-100, -110, 70, 120, "#73799f", "#f5faff"),
    );
    box(
      -193,
      -133,
      386,
      253,
      111,
      grad(0, -134, 0, 125, "#282952", "#0a102b", "#171d3d"),
    );
    oval(-50, -93, 91, 14, "#ffffff16", "", 1, -0.08);
    const blink = Math.pow(Math.max(0, Math.cos(t * 1.51)), 90);
    g.shadowColor = a;
    g.shadowBlur = 24;
    for (let k of [-1, 1]) {
      oval(k * 79 + Math.sin(t) * 4, -17, 19, Math.max(4, 40 * (1 - blink)), a);
      oval(k * 117, 34, 20, 6, "#bc92fcaa");
    }
    if (amp > 0.09) oval(0, 53, 28 + amp * 7, 6 + amp * 25, a);
    else {
      g.beginPath();
      g.moveTo(-29, 42);
      g.quadraticCurveTo(0, 73, 29, 42);
      g.strokeStyle = a;
      g.lineWidth = 9;
      g.lineCap = "round";
      g.stroke();
    }
    g.shadowBlur = 0;
  }
  g.restore();
  box(40, 643, 186, 48, 24, "#090d25bd");
  text("NOVA   /   AI HOST", 133, 674, 18, a);
  if (s.scene != "AI Host" && s.scene != "Full-Screen Avatar")
    text(s.scene, 1045, 676, 22);
  if (s.captions && s.line && s.progress > 0) {
    let words = s.line.split(" "),
      end = Math.max(1, Math.ceil(words.length * (s.progress || 0))),
      chunk = words
        .slice(
          Math.floor((end - 1) / 10) * 10,
          Math.floor((end - 1) / 10) * 10 + 10,
        )
        .join(" ");
    box(74, 561, 1132, 69, 21, "#090b21e8");
    text(chunk, 640, 605, 31);
  }
}
export class Player {
  out: GainNode;
  ac: AudioContext;
  bus: MediaStreamAudioDestinationNode;
  gain: GainNode;
  an: AnalyserNode;
  src: AudioBufferSourceNode;
  id = "";
  played = "";
  start = 0;
  duration = 1;
  init() {
    if (!this.ac) {
      const ac = (this.ac = new AudioContext());
      this.gain = ac.createGain();
      this.an = ac.createAnalyser();
      this.an.fftSize = 1024;
      this.bus = ac.createMediaStreamDestination();
      this.gain.connect(this.an);
      this.out = ac.createGain();
      this.an.connect(this.out);
      this.out.connect(ac.destination);
      this.an.connect(this.bus);
    }
    return this.ac.resume();
  }
  level() {
    if (!this.an) return 0;
    let d = new Float32Array(1024);
    this.an.getFloatTimeDomainData(d);
    return Math.min(1, Math.sqrt(d.reduce((a, x) => a + x * x, 0) / 1024) * 6);
  }
  progress() {
    return this.ac
      ? Math.min(1, (this.ac.currentTime - this.start) / this.duration)
      : 0;
  }
  async sync(s: any) {
    if (!this.ac) return;
    this.out.gain.value = s.monitorOnly ? 0 : 1;
    this.gain.gain.value = s.muted ? 0 : s.volume;
    if (this.id === s.id) return;
    this.id = s.id;
    this.played = "";
    this.src?.stop();
    if (!s.id) return;
    const r = await fetch("/api/audio/" + s.id);
    if (!r.ok) return;
    let data = await this.ac.decodeAudioData(await r.arrayBuffer());
    if (this.id !== s.id) return;
    this.src = this.ac.createBufferSource();
    this.src.buffer = data;
    this.src.connect(this.gain);
    this.start = this.ac.currentTime;
    this.duration = data.duration;
    this.src.start();
    if (this.ac.state === "running") this.played = s.id;
  }
}
export function overlay(params: URLSearchParams) {
  const c = document.createElement("canvas");
  c.width = 1280;
  c.height = 720;
  c.style.cssText = "width:100vw;height:100vh;display:block";
  document.body.append(c);
  let s: any = { scene: "Emergency Privacy Screen" },
    p = new Player();
  if (params.has("privacy")) {
    paint(c, s, 0, 0);
    return;
  }
  p.init();
  function link() {
    const w = new WebSocket(
      "ws://" +
        location.host +
        "/api/overlay?key=" +
        encodeURIComponent(params.get("key") || ""),
    );
    w.onmessage = (e) => {
      s = JSON.parse(e.data);
      p.sync(s);
      w.send(JSON.stringify({ played: p.played }));
    };
    w.onclose = () => {
      p.src?.stop();
      p.id = "";
      s = { scene: "Emergency Privacy Screen" };
      setTimeout(link, 1500);
    };
  }
  link();
  setInterval(
    () =>
      paint(
        c,
        { ...s, progress: p.progress() },
        performance.now() / 1000,
        p.level(),
      ),
    1000 / 30,
  );
}
