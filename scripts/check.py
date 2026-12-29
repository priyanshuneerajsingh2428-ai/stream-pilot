from backend.brain import speech, HOME
from backend.studio import Config
from backend.platforms import obs, secret
import psutil, shutil

print("Memory:", round(psutil.virtual_memory().total / 2**30, 1), "GiB")
print("FFmpeg:", shutil.which("ffmpeg"))
clip, d = speech("Hello, I am Nova. Your studio is ready.", Config().model_dump())
(HOME / "sound-check.wav").write_bytes(clip)
print("Voice test:", round(d, 2), "seconds. Listen to", HOME / "sound-check.wav")
if secret("obs"):
    try:
        print("OBS connected:", obs().get_version().obs_version)
    except Exception:
        print("OBS not responding. Verify port and password in Connections.")
else:
    print(
        "OBS credentials not configured yet. Use Connections for recording or streaming."
    )
