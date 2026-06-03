import os
from pathlib import Path
import threading
import time
import webbrowser

import uvicorn
from app import app as fastapi_app


def _seed_ephemeris() -> None:
    base_dir = Path(__file__).resolve().parent
    bundled_data_dir = base_dir / "skyfield_data"
    if not bundled_data_dir.exists():
        return

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return

    target_dir = Path(local_app_data) / "jyotishganit"
    target_dir.mkdir(parents=True, exist_ok=True)

    for filename in ("de421.bsp", "hip_main.dat"):
        source = bundled_data_dir / filename
        target = target_dir / filename
        if source.exists() and not target.exists():
            target.write_bytes(source.read_bytes())


def _open_browser() -> None:
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:8000")


def main() -> None:
    _seed_ephemeris()
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(fastapi_app, host="127.0.0.1", port=8000, log_level="info")


if __name__ == "__main__":
    main()
