"""Platform controls. Only OBS sends video. Never serialize stream settings."""

from datetime import datetime, timezone, timedelta
import time, httpx, keyring, json, secrets, os, logging
from .brain import HOME

logging.getLogger("obsws_python").disabled = True
for name in [
    "obsws_python.baseclient",
    "obsws_python.reqs",
    "obsws_python.sdk",
    "httpx",
    "httpcore",
]:
    logging.getLogger(name).setLevel(logging.CRITICAL)


def secret(name):
    v = os.environ.get("SP_" + name.upper())
    if v:
        return v
    try:
        return keyring.get_password("StreamPilot", name) or ""
    except Exception:
        return ""


def save_secret(name, value):
    keyring.set_password("StreamPilot", name, value)


def connect_youtube():
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = InstalledAppFlow.from_client_secrets_file(
        str(HOME / "google.json"), ["https://www.googleapis.com/auth/youtube.force-ssl"]
    ).run_local_server(host="127.0.0.1", port=0, timeout_seconds=180, open_browser=True)
    save_secret("google", creds.to_json())


def obs():
    import obsws_python as ws

    password = secret("obs")
    if not password:
        raise ValueError("Save the OBS WebSocket password first")
    return ws.ReqClient(host="127.0.0.1", port=4455, password=password, timeout=4)


SCENES = [
    "Starting Soon",
    "AI Host",
    "Full-Screen Avatar",
    "Screen Sharing",
    "Coding Session",
    "Gaming Commentary",
    "Audience Q&A",
    "Short Break",
    "Technical Difficulties",
    "Stream Ending",
    "Emergency Privacy Screen",
]


def scene(o, name):
    if name not in SCENES:
        raise ValueError("Unknown scene")
    o.set_current_program_scene("SP • " + name)
    if o.get_current_program_scene().current_program_scene_name != "SP • " + name:
        time.sleep(0.65)
        if o.get_current_program_scene().current_program_scene_name != "SP • " + name:
            raise RuntimeError("Scene not confirmed")


def provision(o, url):
    if o.get_stream_status().output_active or o.get_record_status().output_active:
        raise ValueError("Stop OBS outputs first")
    if o.get_scene_collection_list().current_scene_collection_name != "StreamPilot":
        raise ValueError(
            "Create and select a dedicated StreamPilot scene collection in OBS"
        )
    existing = {s["sceneName"] for s in o.get_scene_list().scenes}
    inputs = {i["inputName"] for i in o.get_input_list().inputs}
    v = o.get_video_settings()
    for n in SCENES:
        name = "SP • " + n
        if name not in existing:
            o.create_scene(name)
        private = n == "Emergency Privacy Screen"
        src = "SP Privacy" if private else "SP Nova"
        settings = {
            "url": url + ("&privacy=1" if private else ""),
            "width": v.base_width,
            "height": v.base_height,
            "reroute_audio": True,
            "shutdown": False,
            "restart_when_active": False,
            "fps": 30,
            "fps_custom": True,
        }
        if src not in inputs:
            o.create_input(name, src, "browser_source", settings, True)
            inputs.add(src)
        else:
            if n in ("Starting Soon", "Emergency Privacy Screen"):
                o.set_input_settings(src, settings, True)
            if not any(
                i["sourceName"] == src for i in o.get_scene_item_list(name).scene_items
            ):
                o.create_scene_item(name, src, True)
    scene(o, "AI Host")


Y = "https://www.googleapis.com/youtube/v3/"
K = "https://api.kick.com/public/v1/"


class Platform:
    def __init__(self, c):
        self.c = c
        self.youtube = c["platform"] == "YouTube"
        self.chatid = self.bid = self.page = ""
        self.seen = set()
        self.next_poll = 0
        self.created = False

    def api(self, path, method="GET", body=None, **params):
        if self.youtube:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request

            if not secret("google"):
                raise ValueError("Connect YouTube first")
            creds = Credentials.from_authorized_user_info(json.loads(secret("google")))
            if not creds.valid:
                creds.refresh(Request())
                save_secret("google", creds.to_json())
            token = creds.token
        else:
            token = secret("kick")
        if not token:
            raise ValueError("Missing channel authorization")
        r = httpx.request(
            method,
            (Y if self.youtube else K) + path,
            headers={"Authorization": "Bearer " + token},
            params=params,
            json=body,
            timeout=8,
        )
        if r.status_code >= 400:
            raise ValueError(
                "Platform request failed (HTTP "
                + str(r.status_code)
                + "). Check account, scopes, quota and stream settings."
            )
        return r.json() if r.content else {}

    def check(self, o):
        st = o.get_stream_service_settings().stream_service_settings
        server = str(st.get("server", "")).lower()
        service = str(st.get("service", "")).lower()
        key = st.get("key", "")
        if not key:
            raise ValueError("Use an OBS stream-key profile")
        if self.youtube:
            from urllib.parse import urlsplit

            if not (
                service.startswith("youtube")
                or (urlsplit(server).hostname or "").endswith(".youtube.com")
            ):
                raise ValueError("Select YouTube in OBS")
            account = self.api("channels", part="snippet", mine="true")["items"][0]
            self.owner = account["id"]
            self.label = account["snippet"]["title"]
            streams = self.api(
                "liveStreams", part="cdn,status", mine="true", maxResults=50
            )["items"]
            self.stream = next(
                (
                    i["id"]
                    for i in streams
                    if i["cdn"]["ingestionInfo"]["streamName"] == key
                ),
                "",
            )
            if not self.stream:
                raise ValueError(
                    "OBS key does not match a stream on the connected account"
                )
        else:
            if (
                not secret("kickkey")
                or not secret("kickserver")
                or not secrets.compare_digest(key, secret("kickkey"))
                or server.rstrip("/") != secret("kickserver").lower().rstrip("/")
            ):
                raise ValueError("OBS must match the saved Kick server and key")
            account = self.api("channels")["data"][0]
            self.owner = str(account["broadcaster_user_id"])
            self.label = account["slug"]
            if not account.get("category", {}).get("id"):
                raise ValueError("Set the Kick category in Creator Dashboard")
        if self.c["channel"] != self.owner:
            raise ValueError("Enter the authenticated channel ID: " + self.owner)
        return self.label

    def prepare(self):
        if not self.youtube:
            self.api("channels", "PATCH", {"stream_title": self.c["title"]})
            return
        start = (datetime.now(timezone.utc) + timedelta(seconds=15)).isoformat()
        b = self.api(
            "liveBroadcasts",
            "POST",
            {
                "snippet": {
                    "title": self.c["title"],
                    "description": "AI-hosted by Nova. " + self.c["topic"],
                    "scheduledStartTime": start,
                },
                "status": {
                    "privacyStatus": self.c["privacy"],
                    "selfDeclaredMadeForKids": self.c["kids"],
                },
                "contentDetails": {
                    "enableAutoStart": False,
                    "enableAutoStop": True,
                    "monitorStream": {"enableMonitorStream": False},
                },
            },
            part="snippet,status,contentDetails",
        )
        self.bid = b["id"]
        self.created = True
        self.chatid = b["snippet"].get("liveChatId", "")
        self.api(
            "liveBroadcasts/bind",
            "POST",
            id=self.bid,
            streamId=self.stream,
            part="id,contentDetails",
        )

    def status(self):
        if not self.youtube:
            rows = self.api("livestreams", broadcaster_user_id=self.owner)["data"]
            row = next(
                (r for r in rows if str(r["broadcaster_user_id"]) == self.owner), {}
            )
            return bool(row), row.get("viewer_count")
        row = self.api("liveBroadcasts", part="status,snippet,statistics", id=self.bid)[
            "items"
        ][0]
        self.chatid = row["snippet"].get("liveChatId", self.chatid)
        state = row["status"]["lifeCycleStatus"]
        if state in ("ready", "testing") and not getattr(self, "transitioned", False):
            st = self.api("liveStreams", part="status", id=self.stream)["items"][0][
                "status"
            ]
            if st["streamStatus"] == "active":
                self.api(
                    "liveBroadcasts/transition",
                    "POST",
                    broadcastStatus="live",
                    id=self.bid,
                    part="status",
                )
                self.transitioned = True
        return state == "live", row.get("statistics", {}).get("concurrentViewers")

    def finish(self):
        if self.youtube and self.bid:
            row = self.api("liveBroadcasts", part="status", id=self.bid)["items"][0]
            state = row["status"]["lifeCycleStatus"]
            if state in ("live", "testing"):
                self.api(
                    "liveBroadcasts/transition",
                    "POST",
                    broadcastStatus="complete",
                    id=self.bid,
                    part="status",
                )
            return self.api("liveBroadcasts", part="status", id=self.bid)["items"][0][
                "status"
            ]["lifeCycleStatus"] in ("complete", "ready", "created", "revoked")
        return not self.status()[0] if not self.youtube else True

    def chat(self):
        if (
            not self.youtube
            or not self.chatid
            or time.time() < self.next_poll
            or self.c["kids"]
        ):
            return []
        opts = {"liveChatId": self.chatid, "part": "snippet,authorDetails"}
        if self.page:
            opts["pageToken"] = self.page
        r = self.api("liveChat/messages", **opts)
        self.page = r.get("nextPageToken", "")
        self.next_poll = time.time() + max(
            5, r.get("pollingIntervalMillis", 5000) / 1000
        )
        out = []
        for m in r["items"]:
            if m["id"] in self.seen:
                continue
            self.seen.add(m["id"])
            a = m["authorDetails"]
            s = m["snippet"]
            if not a.get("isChatOwner") and s.get("type") == "textMessageEvent":
                out.append((a["displayName"], s["displayMessage"]))
        return out

    def reply(self, text):
        if self.youtube:
            if self.chatid and not self.c["kids"]:
                self.api(
                    "liveChat/messages",
                    "POST",
                    {
                        "snippet": {
                            "liveChatId": self.chatid,
                            "type": "textMessageEvent",
                            "textMessageDetails": {"messageText": text[:190]},
                        }
                    },
                    part="snippet",
                )
        else:
            self.api("chat", "POST", {"type": "user", "content": text[:450]})


PRESETS = {
    "Lightweight": (1280, 720, 30),
    "Balanced": (1920, 1080, 30),
    "Performance": (1920, 1080, 60),
}


def set_preset(o, name):
    if o.get_stream_status().output_active or o.get_record_status().output_active:
        raise ValueError("Stop OBS outputs first")
    if o.get_scene_collection_list().current_scene_collection_name != "StreamPilot":
        raise ValueError("Select the StreamPilot collection first")
    w, h, fps = PRESETS[name]
    v = o.get_video_settings()
    o.set_video_settings(fps, 1, v.base_width, v.base_height, w, h)
    result = o.get_video_settings()
    if (result.output_width, result.output_height) != (w, h):
        raise ValueError("OBS did not apply that resolution")


def configure_capture(o, name):
    if o.get_stream_status().output_active or o.get_record_status().output_active:
        raise ValueError("Stop OBS outputs first")
    if o.get_scene_collection_list().current_scene_collection_name != "StreamPilot":
        raise ValueError("Select the StreamPilot collection first")
    allowed = [
        i["inputName"]
        for i in o.get_input_list().inputs
        if i["inputKind"]
        in [
            "window_capture",
            "game_capture",
            "dshow_input",
            "v4l2_input",
            "xcomposite_input",
        ]
    ]
    if not name or name not in allowed:
        raise ValueError(
            "Choose a specific OBS window, game or camera input, never a desktop."
        )
    v = o.get_video_settings()
    for label in ["Screen Sharing", "Gaming Commentary", "Coding Session"]:
        sc = "SP • " + label
        items = o.get_scene_item_list(sc).scene_items
        if any(i["sourceName"] not in ("SP Nova", name) for i in items):
            raise ValueError("Remove the previous capture from the SP scenes first")
        if not any(i["sourceName"] == name for i in items):
            o.create_scene_item(sc, name, True)
        for i in o.get_scene_item_list(sc).scene_items:
            if i["sourceName"] == name:
                o.set_scene_item_transform(
                    sc,
                    i["sceneItemId"],
                    {
                        "boundsType": "OBS_BOUNDS_SCALE_INNER",
                        "boundsWidth": v.base_width * 0.72,
                        "boundsHeight": v.base_height * 0.72,
                        "positionX": v.base_width * 0.02,
                        "positionY": v.base_height * 0.14,
                        "alignment": 5,
                    },
                )
                o.set_scene_item_index(sc, i["sceneItemId"], 1)
