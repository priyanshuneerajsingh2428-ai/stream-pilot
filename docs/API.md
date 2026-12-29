# Local API

Run one backend instance on 127.0.0.1:8000. State-changing requests require JSON, the X-Studio header with value 1, and a local origin if supplied. Do not expose this service to outside clients. Its protections assume a trusted operating system user.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/state | Public-to-local operator state, settings, sessions, notes and health |
| GET | /api/export/csv, /api/export/pdf, /api/export/json | Latest 40 session reports |
| GET | /api/audio/{id} | Active speech segment as PCM WAV |
| POST | /api/save | Full configuration object from state.config |
| POST | /api/preview, /api/record | Start browser rehearsal or dedicated OBS local recording. Send {} |
| POST | /api/speak, /api/chat | Send {"text":"Hello"} as a spoken line or local test message |
| POST | /api/skip, /api/pause, /api/mute | Interrupt a line or toggle host controls |
| POST | /api/stop, /api/panic | Normal stop or emergency stop plus schedule cancellation |
| POST | /api/scene | Select an allowlisted name from state.scenes |
| POST | /api/models, /api/plan, /api/generate, /api/vision | Query Ollama and run local host tasks |
| POST | /api/obs, /api/setup, /api/verify | Test OBS, install scenes or validate channel |
| POST | /api/broadcast, /api/schedule | Use dashboard review and authorization flow |
| WS | /api/overlay | Authenticated local browser-source heartbeat and presentation state |
| POST on port 8091 | /kick | Optional isolated signed webhook |

Session start requests are asynchronous. Inspect phase, events and the platform's actual channel page. A successful request alone does not mean the channel is live.
