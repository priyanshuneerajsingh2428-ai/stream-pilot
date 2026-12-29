"""Deterministic offline export with the same Canvas presenter as the studio.
Install playwright and its Chromium browser before using this optional command."""

import subprocess, tempfile, wave, sys, os, math, array
from pathlib import Path
from playwright.sync_api import sync_playwright
from backend.brain import speech, ROOT
from backend.studio import Config
from backend.brain import safe


def render(text, output):
    if not safe(text):
        raise ValueError("Enter a short script of up to 500 characters")
    audio, duration = speech(text, Config().model_dump())
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        tmp = Path(folder)
        wav = tmp / "nova.wav"
        wav.write_bytes(audio)
        with wave.open(str(wav)) as w:
            values = array.array("h", w.readframes(w.getnframes()))
        frames = math.ceil((duration + 1.2) * 30)
        profile = []
        for i in range(frames):
            k = i * 800 - 12000
            sample = values[max(0, k) : max(0, k + 800)]
            profile.append(
                min(
                    1,
                    math.sqrt(sum(x * x for x in sample) / max(len(sample), 1)) / 4900,
                )
            )
        b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
        pg = b.new_page()
        pg.set_content('<canvas width="1280" height="720"></canvas>')
        pg.add_script_tag(path=str(ROOT / "frontend/dist/presenter.js"))
        pg.evaluate("s=>window.line=s", text)
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "image2pipe",
            "-framerate",
            "30",
            "-vcodec",
            "mjpeg",
            "-i",
            "-",
            "-i",
            str(wav),
            "-af",
            "adelay=500:all=1,apad",
            "-t",
            str(frames / 30),
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "144k",
            "-movflags",
            "+faststart",
            output,
        ]
        import base64

        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for i, amp in enumerate(profile):
                data = pg.evaluate(
                    """([t,amp,progress])=>{
                const c=document.querySelector('canvas')
                Presenter.paint(c,{scene:'AI Host',line:progress>=0 && progress<1?window.line:'',captions:true,progress},t,amp)
                return c.toDataURL('image/jpeg',0.93).split(',')[1]
                }""",
                    [i / 30, amp, (i / 30 - 0.5) / duration],
                )
                proc.stdin.write(base64.b64decode(data))
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg failed")
        b.close()
        print("Exported", output, "frames", frames, "seconds", frames / 30)


if __name__ == "__main__":
    render(
        sys.argv[1]
        if len(sys.argv) > 1
        else "Hello, I am Nova, your virtual host. Welcome to Stream Pilot! Today, we will explore how a neural network learns from its mistakes. What would you like to ask me?",
        sys.argv[2] if len(sys.argv) > 2 else "Nova.mp4",
    )
