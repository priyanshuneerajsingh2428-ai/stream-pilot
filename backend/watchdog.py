"""Independent observer for sessions started by this local studio."""

import sys, time
from pathlib import Path
from .brain import HOME
from .platforms import obs
import psutil


def watch(pid, path, kind, deadline):
    # This file exists only for output explicitly started by this app.
    while path.exists():
        if (
            not psutil.pid_exists(pid)
            or time.time() > deadline + 12
            or time.time() - path.stat().st_mtime > 25
        ):
            break
        time.sleep(1)
    if not path.exists():
        return
    for _ in range(5):
        if not path.exists():
            return
        try:
            client = obs()
            if not path.exists():
                return
            streaming = kind == "broadcast"
            status = client.get_stream_status if streaming else client.get_record_status
            if status().output_active:
                (client.stop_stream if streaming else client.stop_record)()
            else:
                path.unlink(missing_ok=True)
                return
        except Exception:
            pass
        time.sleep(2)


if __name__ == "__main__":
    watch(
        int(sys.argv[1]), HOME / Path(sys.argv[2]).name, sys.argv[3], float(sys.argv[4])
    )
