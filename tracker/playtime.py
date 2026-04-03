import json
import os
import threading
import time
from pathlib import Path

from . import runtime

STATS_FILE = Path(__file__).parent.parent / "stats" / "playtime_data.json"
ONLINE_FILE = Path(__file__).parent.parent / "stats" / "online_players.json"

_sessions = {}
_playtime = {}
_lock = threading.Lock()  # guards both _sessions and _playtime


def load():
    global _playtime
    if STATS_FILE.exists():
        text = STATS_FILE.read_text().strip()
        if text:
            _playtime = json.loads(text)
    _save_online()


def save():
    # atomic write: external readers always see a complete file, never a partial one
    STATS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(_playtime, indent=2))
    os.replace(tmp, STATS_FILE)


def _save_online():
    tmp = ONLINE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(list(_sessions.keys()), indent=2))
    os.replace(tmp, ONLINE_FILE)


def _autosave():
    with _lock:
        now = time.time()
        for name in list(_sessions):
            minutes = (now - _sessions[name]) / 60
            _playtime[name] = round(_playtime.get(name, 0) + minutes, 2)
            _sessions[name] = now
        if _sessions:
            save()


def start_autosave(interval_minutes):
    def loop():
        while True:
            time.sleep(interval_minutes * 60)
            _autosave()
            runtime.autosave()

    t = threading.Thread(target=loop, daemon=True)
    t.start()


def process_line(line):
    if line.startswith("<"):  # ignore chat messages
        return
    if line.endswith(" has joined."):
        name = line[: -len(" has joined.")]
        with _lock:
            _sessions[name] = time.time()
            _save_online()
            if len(_sessions) == 1:
                runtime.players_joined()
    elif line.endswith(" has left."):
        name = line[: -len(" has left.")]
        with _lock:
            if name in _sessions:
                minutes = (time.time() - _sessions.pop(name)) / 60
                _playtime[name] = round(_playtime.get(name, 0) + minutes, 2)
                save()
                _save_online()
                if len(_sessions) == 0:
                    runtime.players_all_left()
