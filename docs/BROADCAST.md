# Operator checklist

## OBS

1. Install OBS Studio with the Browser Source and WebSocket components. Use a dedicated OBS profile and a new scene collection named exactly StreamPilot. Turn off global Desktop Audio, Mic/Aux, monitoring loops, automatic stream starts and automatic recording. Remove any unwanted sources. Never share the OBS process with an unrelated broadcast.
2. Open Tools → WebSocket Server Settings. Enable authentication and use port 4455. Keep that port private. Save the password in StreamPilot → Connections. The app uses Windows Credential Manager. Do not send keys in chat.
3. Use Check OBS, then Install scenes. This creates eleven SP scenes plus the SP Nova and SP Privacy browser sources. Reinstall after changing the base canvas size or resetting app data. Do not expose the source URL, which includes a local overlay token. The source heartbeat should change to Connected.
4. Check SP Nova in the OBS audio mixer. Use Control audio via OBS, leave it unmuted, and include it on track 1. Start with a 16:9 base canvas and Lightweight output. Apply to OBS changes output resolution and FPS. Select H.264 hardware encoding if available, otherwise use an encoder that passes a recording test on your PC. Set AAC audio and a platform-compatible bitrate manually. Run a real upload test and leave headroom before increasing resolution. Additional presets change dimensions and FPS only. Check the OBS stats window during a sustained test.
5. Click OBS record in Live studio. Confirm movement and clean speech in the saved OBS recording. Check sync and adjust audio offset in OBS if necessary. The dashboard's Canvas preview represents the host layer. Inspect OBS Program for actual capture sources, transitions and audio.
6. Optional screen analysis or sharing requires an explicit source. In OBS create a named window, game or webcam input in a separate staging scene. Select a single safe application, never a full desktop. In Settings enter the exact source name, grant permission, save, then Attach source to OBS scenes. Review all three scenes before switching. Vision additionally needs an installed local multimodal model. Use Describe frame for manual commentary. With automatic narration enabled, approved frames may be analyzed periodically by local Ollama. Disable private notifications and ensure no sensitive windows are visible.
7. Emergency Privacy Screen hides the picture and interrupts speech. Emergency stop additionally cancels pending schedules. For independent emergency control run `.\.venv\Scripts\python.exe -m scripts.emergency` to stop both streaming and recording on the dedicated OBS instance. If disconnected, use OBS directly. A watchdog is a backup only. Verify output stopped in the platform dashboard.

## YouTube

- Enable live streaming on your channel. In Google Cloud enable YouTube Data API v3, set up the consent screen with the correct test users and download an OAuth Desktop client to %USERPROFILE%\.streampilot\google.json.
- Select YouTube, enter your channel ID, choose Private for testing, set the audience correctly and save. Connect YouTube opens the Google consent flow on the local computer. Approve only your own account. The application stores the refresh credentials through the operating system credential store.
- Select a YouTube stream-key profile in OBS. Use a reusable key belonging to this account. The backend compares it with up to 50 live streams returned by the API. A managed profile that hides its key may require switching to stream-key setup. Click Check channel and inspect Activity if it fails.
- Go live creates a broadcast with your title, description, privacy and audience setting. It binds the matching stream, starts OBS after authorization, waits for active ingestion and requests the live transition. A failed preflight can leave a scheduled event in YouTube Studio. Remove stale events manually. Chat polling respects the API interval. Child-directed streams disable these chat features. Chat can be unavailable for private events.
- Check the stream in YouTube Studio. Use End session and confirm the event is complete. The application does not change privacy automatically.

## Kick

- In Kick Creator Dashboard choose the channel, set a category and verify your stream title. Copy that account's server URL and key to a dedicated custom OBS profile. Save matching values in Connections. A stream key is secret. Confirm this account manually because an API token alone cannot prove ownership of an OBS key.
- Obtain an authorized Kick user OAuth token using the official developer application flow. Enable the scopes needed for channel access and updates, livestream status and optional chat writing. Paste it only into the local password field. Supply the numeric broadcaster ID. Use public visibility and save. Check channel validates the authorized account and compares OBS credentials with the saved pair. Refresh expired tokens manually. The app updates your Kick stream title during broadcast preparation.
- Optional incoming Kick chat requires a developer app, an HTTPS endpoint and a subscription to chat.message.sent for your broadcaster. Save the official webhook verification public key in PEM format at %USERPROFILE%\.streampilot\kick.pem. Run `.\start.ps1 -KickWebhook`. Route only the HTTPS event path to the separate 127.0.0.1:8091/kick listener, preserving the raw request and Kick headers. Never publish ports 8000, 5173 or 4455. Signed messages are checked for timestamp, duplicate ID and broadcaster before use. Without this setup only local test chat and other authorized capabilities are available.
- Kick is treated as public. Verify the video and audio locally first.

## Scheduling and controls

Use Autonomous mode, save the channel and script, configure OBS and confirm the source heartbeat. Choose a future time and explicitly authorize the schedule. The job stores the approved configuration and a fingerprint of the OBS destination. A mismatch blocks the job. Inspect OBS sources and account permissions again after any changes. Cancel and recreate schedules when changing settings. The studio, OBS, machine, internet and selected models must be available at start time. A sleeping laptop cannot broadcast. Missed and overlapping slots are skipped. Recurrences use the selected time zone, default Asia/Kolkata.

Optional scripts/register.ps1 registers the local backend at Windows sign-in with Task Scheduler. It does not configure channel credentials, start OBS or enable Kick webhooks. Remove it with Unregister-ScheduledTask -TaskName StreamPilotLocalStudio. Never rely on an untested unattended broadcast.

## Privacy and troubleshooting

Only authorized, original or licensed material should go on air. Nova is visibly labeled as an AI host. Review platform disclosure requirements and moderate chat. Keyword filters cannot catch every hostile or inappropriate message. Start in Manual mode before permitting autonomous replies. Local host notes can be used in generated or spoken replies. Store only approved information.

Reports and notes are in %USERPROFILE%\.streampilot\studio.sqlite. Delete old notes in Memory, remove saved keys in Windows Credential Manager and revoke platform access from the account when retiring the app. Session logs and recent chat are kept in memory. Only trust local processes on this computer. The API is designed for a single user on loopback. Do not proxy it onto the internet.

No sound → check sound-check.wav, Windows voice language, FFmpeg, browser autoplay, OBS mixer mute and track settings. No picture → verify browser component, service port, scene collection and source URL. A failed chat or channel call → check scopes, OAuth expiry, account status, API quotas and creator dashboard. Restore authorization before retrying.

References: https://obsproject.com/kb/remote-control-guide · https://developers.google.com/youtube/v3/live/getting-started · https://help.kick.com/en/articles/7066931-how-to-stream-on-kick-com · https://docs.kick.com/
