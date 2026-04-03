import json
import os
import threading
import time
from pathlib import Path

STATS_FILE = Path(__file__).parent.parent / "stats" / "runtime_data.json"

_start = None
_active_start = None  # non-None only while players are online
_total_minutes = 0.0
_active_minutes = 0.0
_lock = threading.Lock()  # guards all state above


def load():
    global _total_minutes, _active_minutes
    if STATS_FILE.exists():
        text = STATS_FILE.read_text().strip()
        if text:
            data = json.loads(text)
            _total_minutes = data.get("total_minutes", 0.0)
            _active_minutes = data.get("active_minutes", 0.0)


def save():
    # atomic write: external readers always see a complete file, never a partial one
    STATS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({
        "total_minutes": round(_total_minutes, 2),
        "active_minutes": round(_active_minutes, 2),
    }, indent=2))
    os.replace(tmp, STATS_FILE)


def start():
    global _start
    with _lock:
        _start = time.time()


def players_joined():
    global _active_start
    with _lock:
        if _active_start is None:
            _active_start = time.time()


def players_all_left():
    global _active_minutes, _active_start
    with _lock:
        if _active_start is not None:
            _active_minutes += (time.time() - _active_start) / 60
            _active_start = None
            save()


def autosave():
    global _total_minutes, _active_minutes, _start, _active_start
    with _lock:
        if _start is None:
            return
        now = time.time()
        _total_minutes += (now - _start) / 60
        _start = now
        if _active_start is not None:
            _active_minutes += (now - _active_start) / 60
            _active_start = now
        save()
