# StreamPilot AI

A local Windows studio for a synthetic presenter. Nova reads a script, answers questions and animates in time with speech. Rehearse in a browser, export a video, or connect a dedicated OBS instance to one authorized destination.

![Actual studio during local testing](docs/studio.png)

## First rehearsal on Windows 11

1. Install Python 3.12 with the Windows Python launcher and FFmpeg with the command line tools on PATH. Check with `py -3.12 -V` and `ffmpeg -version`. If you use winget, the package IDs are Python.Python.3.12 and Gyan.FFmpeg. Reopen the terminal after installation.
2. Extract the entire ZIP. Open the folder containing setup.ps1 in File Explorer. Type powershell in the address bar and press Enter. Use a normal user account. No admin rights or Node.js are required for the included prebuilt dashboard.
3. Read the scripts before running them. Use the commands below from the extracted folder.

```powershell
.\setup.ps1
.\start.ps1
```

If local policy prevents running a downloaded script, follow your organization's policy. The equivalent direct commands are:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.check
.\.venv\Scripts\python.exe -m backend.main
```

Open http://127.0.0.1:8000 in Chrome or Edge. Keep the server terminal open. Use one studio tab. The default language is English. First launch is offline and no platform credentials are needed.

- Select **Start rehearsal**, then **Record clip**. Leave the tab visible and wait for the opening. In the chat box try “What is backpropagation?” The offline lesson retrieves a matching answer. This is a small English knowledge base.
- **Save clip** downloads a WebM from your browser. **End session** creates a report. The browser capture depends on machine load and can drift or drop frames. The deterministic MP4 export below is useful for standalone narrated segments.
- In **Content planner**, edit the title, topic, duration, pacing and script. Keep each spoken line under 500 characters. Save before starting another session.
- In **Host & voice**, Manual waits for operator input. Assisted plays scripted segments and handles messages. Autonomous additionally permits scheduling. An empty model field uses scripted narration and optional lesson Q&A. The last line ends OBS output if there is no model to continue. A custom portrait has a voice indicator. The original Nova avatar has an animated mouth driven by audio amplitude.
- In **Settings**, optionally enable a local model. Avoid sensitive information in saved notes, scripts and captured sources. The model cannot issue studio control commands. Check chat moderation with your intended audience before running a public broadcast.
- **Emergency stop** clears all future studio schedules and requests immediate shutdown of the current studio output. Verify the result in OBS and the platform dashboard. Use Ctrl+C in the server terminal to quit after the session ends.

## Optional local AI

Install Ollama, then install a small model, for example `ollama pull qwen2.5:1.5b`. Make sure its local service is running. Use Settings → Find Ollama models, select the exact model name under Chat model and save. Confirm Improvise and Draft with Ollama work before connecting to a channel. For an 8 GB machine start with 720p30, one small model, no vision and one source. The local script and voice work without Ollama. No news retrieval is included. Provide verified facts yourself.

For Piper or microphone transcription run `.\setup.ps1 -OptionalVoice`. Put a licensed Piper model and matching configuration in `$HOME\.streampilot` as voice.onnx and voice.onnx.json. Choose Piper in Host & voice. System voice uses Windows System.Speech. Hindi needs an accessible Hindi voice. Hinglish pronunciation depends on the chosen model. Flite requires an FFmpeg build with that filter and speaks English. The microphone button records up to 15 seconds for local transcription into an editable line. Faster-Whisper downloads the tiny model on first use. Review text before pressing Speak.

## Reproducible offline MP4

This optional renderer calls the same Canvas code as the studio. It measures actual synthesized audio in 1/30-second intervals and renders matching frames. It does not require OBS or a channel. Run from the project root.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m scripts.render "Hello, I am Nova. Welcome to our lesson." lesson.mp4
```

Choose a new output path each time. FFmpeg replaces an existing file with that name.

## Streaming

Read [the broadcast checklist](docs/BROADCAST.md) before connecting OBS. Start with a local OBS recording and then a private YouTube test. Public streaming requires an explicit GO LIVE approval or a previously approved, matching schedule. Kick is treated as public. No live channel or schedule is configured in the package.

## Architecture

```mermaid
flowchart LR
  Operator[React operator console] -->|Loopback HTTP| API[FastAPI]
  API --> Coordinator[Session controller and scheduler]
  Coordinator --> SQLite[(Local notes, schedules and reports)]
  Coordinator --> Host[Scripts, local QA or Ollama]
  Host --> TTS[System voice, Piper or Flite]
  TTS -->|WAV| Overlay[Canvas and Web Audio]
  Coordinator -->|WebSocket state| Overlay
  Overlay -->|Browser source| OBS[OBS Studio]
  Coordinator -->|Authenticated WebSocket| OBS
  OBS -->|Audio and video| Channel[YouTube or Kick]
  Channel -->|YouTube polling or signed Kick events| Coordinator
```

- backend/studio.py handles scheduling, output lifecycle, speech queue, cooldowns, memory, health and reports. A separate watchdog attempts to stop the current output after a crash, lost heartbeat or deadline.
- backend/brain.py implements local synthesis, filtering, topic and reply generation, image commentary and optional transcription.
- backend/platforms.py controls OBS, Google authorization, broadcast lifecycle, chat and Kick REST operations.
- backend/main.py serves the local dashboard, overlay socket, exports, controls and isolated optional webhook listener.
- frontend/src holds the React interface and the shared Canvas presenter. frontend/dist contains the compiled dashboard. The Inter license is included in docs.

## Development and verification

Use Node 22.12+ for frontend development. From frontend, run `npm ci`, then `npm run build` to regenerate dist and presenter.js. Run `npm run dev` for the Vite development server on port 5173 with a running Python API on 8000. During normal use the one Python process serves the compiled UI on 8000. Do not publish the operator dashboard on public static hosting.

Run `.\.venv\Scripts\python.exe -m pytest -q` from the project root. The CI workflow runs the Python suite and the TypeScript production build. See [test scope and limitations](docs/TESTING.md) and [API notes](docs/API.md).

## Get the source

[Download the Windows project ZIP](https://github.com/priyanshuneerajsingh2428-ai/stream-pilot/archive/refs/heads/main.zip) or clone this repository.

```powershell
git clone https://github.com/priyanshuneerajsingh2428-ai/stream-pilot.git
Set-Location stream-pilot
```

For contributions, use a feature branch, add regression tests, rebuild the UI when changing it, and keep integration secrets and private media outside the repository.
