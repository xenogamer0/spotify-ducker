"""End-to-end check with two fake apps playing an almost silent tone. Windows only.

    python test/test_duck.py
"""
import json, os, shutil, subprocess, sys, tempfile, time
from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume

HERE = os.path.dirname(os.path.abspath(__file__))
TONE = os.path.join(HERE, "tone.py")
HIDDEN = subprocess.CREATE_NO_WINDOW
# A venv's python.exe only starts the real one, which would play under its own name.
BASE = sys.base_prefix


def volume(pid, value=None):
    for s in AudioUtilities.GetAllSessions():
        if s.ProcessId == pid:
            v = s._ctl.QueryInterface(ISimpleAudioVolume)
            if value is not None:
                v.SetMasterVolume(value, None)
            return round(v.GetMasterVolume(), 3)


def main():
    work = tempfile.mkdtemp()
    fakes = {n: os.path.join(BASE, n + ".exe") for n in ("fakespotify", "fakewhatsapp")}
    procs = []

    def start(*args):
        procs.append(subprocess.Popen(args, creationflags=HIDDEN))
        return procs[-1]

    try:
        for exe in fakes.values():
            shutil.copy(os.path.join(BASE, "python.exe"), exe)
        shutil.copy(os.path.join(HERE, "..", "spotify_duck.py"), work)
        with open(os.path.join(work, "config.json"), "w") as f:
            json.dump({"target_apps": ["fakespotify"], "trigger_apps": ["fakewhatsapp"], "duck_percent": 25}, f)
        start(sys.executable, os.path.join(work, "spotify_duck.py"))
        spotify = start(fakes["fakespotify"], TONE, "40")
        time.sleep(3)
        volume(spotify.pid, 0.8)
        time.sleep(1)
        got = [volume(spotify.pid)]
        start(fakes["fakewhatsapp"], TONE, "6")
        time.sleep(3)
        got.append(volume(spotify.pid))
        time.sleep(6)
        got.append(volume(spotify.pid))
    finally:
        for p in procs:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        time.sleep(1)
        for exe in fakes.values():
            if os.path.exists(exe):
                os.remove(exe)
        shutil.rmtree(work, ignore_errors=True)

    print("before, during, after:", got)
    assert got == [0.8, 0.2, 0.8], got


if __name__ == "__main__":
    main()
