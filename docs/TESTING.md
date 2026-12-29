# Verification and release scope

- A clean Python 3.12 Linux environment installed requirements.txt. Twenty tests passed. The suite includes actual FFmpeg Flite speech and WAV decoding, simulated platform and OBS lifecycles, signature verification and replay rejection, source-loss handling, emergency shutdown, local Q&A, scheduling, data exports and stale-generation cancellation. TestClient emitted a dependency deprecation warning.
- TypeScript and Vite production builds succeeded. Chromium exercised the rehearsal, WebM recording, test chat and session completion. All eight tabs fit a 390-pixel viewport. docs/studio.png shows the desktop rehearsal interface.
- The independent sample MP4 used scripts/render.py, a real Flite voice, the shared Canvas presenter and FFmpeg. 341 video frames at 30 fps, H.264 1280x720 and AAC, both tracks starting at zero and ending within one millisecond. Sampled 2.5-second windows showed the strongest correlation between mouth size and audio amplitude at zero-frame lag. This is volume animation, not a phoneme model.
- Browser MediaRecorder timing varied under load. For accurate offline timing use scripts/render.py. Check the OBS recording on your target hardware separately.

## Remaining integration work

This environment had no connected Windows desktop, local OBS instance, authenticated YouTube or Kick channel, installed Ollama model, Piper voice, Faster-Whisper model or real chat webhook subscription. No live broadcast was attempted. Verify the platform behavior and permissions with your accounts before relying on a schedule. Windows setup and optional model paths need a target-machine test.

The release targets one channel per session. It does not implement simultaneous restreaming, automatic upload speed measurement, encoder selection, automatic Kick token renewal or webhook registration, an embedded general-purpose language model, or 3D avatars. Hardware tuning and source selection are operator tasks. No cloud LLM keys or paid subscriptions are required for the local lesson. Reports use available values, not estimated audience numbers. Filters, privacy controls and the watchdog reduce risk but do not guarantee safe unattended publication.

Future work includes testing a Windows hardware matrix, ingest bandwidth preflight, an interactive Kick OAuth client, more voice packs, and opt-in multi-destination support.
