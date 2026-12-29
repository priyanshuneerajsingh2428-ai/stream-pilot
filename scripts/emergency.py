"""Independent local emergency command for the dedicated OBS instance."""

from backend.platforms import obs
import time


def emergency():
    o = obs()
    if o.get_stream_status().output_active:
        o.stop_stream()
    if o.get_record_status().output_active:
        o.stop_record()
    for _ in range(12):
        if (
            not o.get_stream_status().output_active
            and not o.get_record_status().output_active
        ):
            print(
                "OBS stream and recording are off. Confirm channel completion separately."
            )
            return
        time.sleep(1)
    raise SystemExit("STOP NOT VERIFIED. Check OBS immediately.")


if __name__ == "__main__":
    emergency()
