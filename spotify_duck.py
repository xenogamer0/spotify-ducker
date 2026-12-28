"""Abaixa o volume do Spotify (so a sessao dele no mixer) enquanto o WhatsApp toca audio."""
import ctypes, json, os, socket, sys, time, traceback
from ctypes import wintypes
import psutil
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioMeterInformation, ISimpleAudioVolume

DIR = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(DIR, "config.json")
STATE = os.path.join(DIR, "state.json")
LOG = os.path.join(DIR, "duck.log")
DEFAULT = {
    "duck_percent": 20,          # Spotify cai para X% do volume que estava
    "target_apps": ["spotify"],  # sessoes que serao abaixadas
    "trigger_apps": ["whatsapp"],  # apps de audio que disparam (desktop)
    "browser_apps": ["chrome", "msedge", "firefox", "brave", "opera", "vivaldi"],
    "browser_title": "whatsapp",   # aba ativa com esse titulo = WhatsApp Web
    "peak_threshold": 0.002,
    "release_seconds": 1.5,
    "poll_seconds": 0.15,
}

def log(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200_000:
            os.replace(LOG, LOG + ".old")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass

def load_cfg():
    cfg = dict(DEFAULT)
    try:
        with open(CFG, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except FileNotFoundError:
        with open(CFG, "w", encoding="utf-8") as f:
            json.dump(DEFAULT, f, indent=2)
    except Exception as e:
        log(f"config invalida, usando padrao: {e}")
    return cfg

user32 = ctypes.windll.user32
WNDENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

def window_pids(needle):
    """PIDs com janela visivel cujo titulo contem `needle`."""
    pids = set()
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if needle in buf.value.lower():
                    p = wintypes.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
                    pids.add(p.value)
        return True
    user32.EnumWindows(WNDENUM(cb), 0)
    return pids

def lineage(pid):
    """(nomes, pids) do processo e ancestrais."""
    names, pids = [], set()
    try:
        p = psutil.Process(pid)
        for _ in range(8):
            names.append(p.name().lower()); pids.add(p.pid)
            p = p.parent()
            if p is None: break
    except psutil.Error:
        pass
    return names, pids

def any_in(names, keys):
    return any(k in n for n in names for k in keys)

def sessions():
    out = []
    for s in AudioUtilities.GetAllSessions():
        if s.ProcessId:
            out.append(s)
    return out

def peak(s):
    try:
        return s._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue()
    except Exception:
        return 0.0

def vol_iface(s):
    return s._ctl.QueryInterface(ISimpleAudioVolume)

def trigger_active(cfg, sess):
    wa_pids = None
    for s in sess:
        if peak(s) < cfg["peak_threshold"]:
            continue
        names, pids = lineage(s.ProcessId)
        if any_in(names, cfg["trigger_apps"]) and not any_in(names, cfg["target_apps"]):
            return True
        if any_in(names[:1] + names[1:2], cfg["browser_apps"]) or any_in(names, cfg["browser_apps"]):
            if wa_pids is None:
                wa_pids = window_pids(cfg["browser_title"])
            if wa_pids & pids:
                return True
    return False

def targets(cfg, sess):
    return [s for s in sess if any_in(lineage(s.ProcessId)[0][:1], cfg["target_apps"])]

def save_state(d):
    try:
        if d: json.dump(d, open(STATE, "w"))
        elif os.path.exists(STATE): os.remove(STATE)
    except OSError:
        pass

def main():
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", 47653))
    except OSError:
        print("ja esta rodando"); return
    import comtypes; comtypes.CoInitialize()
    ducked = {}  # pid -> (volume_original, volume_aplicado)
    # recupera se travou/foi morto abaixado
    try:
        old = json.load(open(STATE))
        for s in targets(load_cfg(), sessions()):
            if str(s.ProcessId) in old:
                vol_iface(s).SetMasterVolume(old[str(s.ProcessId)][0], None)
        save_state({})
    except Exception:
        pass
    last_active, log_state = 0.0, False
    log("iniciado")
    while True:
        try:
            cfg = load_cfg()
            sess = sessions()
            now = time.time()
            if trigger_active(cfg, sess):
                last_active = now
            active = now - last_active < cfg["release_seconds"]
            if active != log_state:
                log("WhatsApp tocando: abaixando" if active else "WhatsApp parou: restaurando")
                log_state = active
            for s in targets(cfg, sess):
                v = vol_iface(s)
                cur = v.GetMasterVolume()
                if active:
                    orig, applied = ducked.get(s.ProcessId, (None, None))
                    if orig is None:
                        orig = cur
                    elif abs(cur - applied) > 0.01:   # usuario mexeu: nova referencia
                        orig = cur
                    new = max(0.0, min(1.0, orig * cfg["duck_percent"] / 100))
                    if abs(cur - new) > 0.005:
                        v.SetMasterVolume(new, None)
                    ducked[s.ProcessId] = (orig, new)
                elif s.ProcessId in ducked:
                    orig, applied = ducked.pop(s.ProcessId)
                    if abs(cur - applied) <= 0.01:    # so restaura se o usuario nao mexeu
                        v.SetMasterVolume(orig, None)
            for pid in [p for p in ducked if not any(s.ProcessId == p for s in sess)]:
                ducked.pop(pid)
            save_state({str(k): v for k, v in ducked.items()})
        except Exception:
            log("erro: " + traceback.format_exc().splitlines()[-1])
            time.sleep(2)
        time.sleep(cfg["poll_seconds"] if 'cfg' in dir() else 0.2)

if __name__ == "__main__":
    main()
