import subprocess
import sys
from pathlib import Path

from tracker import playtime, runtime

SERVER_PATH = Path(__file__).parent / "server-files"
CMD = [f"{SERVER_PATH}/TerrariaServer.bin.x86_64", "-config", "serverconfig.txt"]
AUTOSAVE_INTERVAL_MINUTES = 1


def run():
    playtime.load()
    runtime.load()
    runtime.start()
    playtime.start_autosave(AUTOSAVE_INTERVAL_MINUTES)
    proc = subprocess.Popen(
        CMD,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=SERVER_PATH,
    )
    for line in proc.stdout:
        line = line.rstrip()
        print(line, flush=True)
        playtime.process_line(line)
    return proc.wait()


if __name__ == "__main__":
    sys.exit(run())
