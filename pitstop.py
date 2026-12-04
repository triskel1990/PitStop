"""PitStop: one library and one settings screen for the Switch 2 ports in the parent folder."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import wintools

FROZEN = getattr(sys, "frozen", False)  # running as PitStop.exe
APP_DIR = Path(sys.executable).parent if FROZEN else Path(__file__).resolve().parent  # state.json, covers/, games.json override
BUNDLE = Path(getattr(sys, "_MEIPASS", APP_DIR))  # index.html and the default games.json, inside the exe
STATE = APP_DIR / "state.json"
COVER_NAMES = ("cover.png", "cover.jpg", "cover.jpeg", "cover.webp")
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon",
        ".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg"}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WINDOW = None  # the pywebview window, once open


# ---------- ini files: change only the asked keys, keep comments and everything else ----------

def _key_re(key):
    return re.compile(r"^(\s*" + re.escape(key) + r"\s*=[ \t]*)([^\r\n]*?)([ \t]*)(\r?\n?)$", re.IGNORECASE)


def ini_get(text, key):
    rx = _key_re(key)
    for line in text.splitlines(keepends=True):
        m = rx.match(line)
        if m:
            return m.group(2)
    return None


def ini_set(text, section, key, value):
    lines = text.splitlines(keepends=True)
    nl = "\r\n" if "\r\n" in text else "\n"
    rx = _key_re(key)
    for i, line in enumerate(lines):
        m = rx.match(line)
        if m:
            lines[i] = m.group(1) + value + (m.group(4) or "")
            return "".join(lines)
    new = key + (" = " if section else "=") + value + nl
    if lines and not lines[-1].endswith(("\n", "\r")):
        lines[-1] += nl
    if section:
        head = re.compile(r"^\s*\[" + re.escape(section) + r"\]\s*$", re.IGNORECASE)
        start = next((i for i, l in enumerate(lines) if head.match(l)), None)
        if start is None:
            lines += [nl, "[" + section + "]" + nl, new]
        else:
            end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
            while end > start + 1 and not lines[end - 1].strip():
                end -= 1  # insert before the blank lines that close the section
            lines.insert(end, new)
    else:
        lines.append(new)
    return "".join(lines)


def read_text(path):
    return path.read_text(encoding="utf-8", errors="surrogateescape") if path.exists() else ""


def write_text(path, text):
    tmp = path.with_suffix(path.suffix + ".pitstop-tmp")
    with open(tmp, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(text)
    os.replace(tmp, path)  # never leave a half-written config


# ---------- library ----------

def load_library():
    own = APP_DIR / "games.json"  # a games.json next to the exe wins over the built-in one
    return json.loads((own if own.exists() else BUNDLE / "games.json").read_text(encoding="utf-8"))


def load_games():
    return load_library()["games"]


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"configured": {}}


def save_state(state):
    STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")


def has_games(folder):
    return any((Path(folder) / g["folder"] / g["exe"]).exists() for g in load_games())


def games_root():
    """The folder that holds the game folders: the one picked, else next to PitStop, else its parent."""
    picked = load_state().get("games_root")
    for c in (picked, APP_DIR, APP_DIR.parent):
        if c and has_games(c):
            return Path(c)
    return Path(picked) if picked else APP_DIR.parent


def ask_windows(dialog, **kw):
    """Windows' own file or folder picker, over the PitStop window. Returns a path or None."""
    if WINDOW is None:
        raise RuntimeError("le sélecteur de fichiers n'existe que dans la fenêtre PitStop")
    import webview
    kind = webview.FOLDER_DIALOG if dialog == "folder" else webview.OPEN_DIALOG
    picked = WINDOW.create_file_dialog(kind, **kw)
    return picked[0] if picked else None


def pick_games_root():
    """Returns (folder or None, games found in it); remembers a folder with games."""
    out = ask_windows("folder")
    if not out:
        return None, False
    found = has_games(out)
    if found:
        state = load_state()
        state["games_root"] = out
        save_state(state)
    return out, found


def game_dir(g):
    return games_root() / g["folder"]


def find_game(gid):
    return next((g for g in load_games() if g["id"] == gid), None)


COVERS = APP_DIR / "covers"
COVER_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def chosen_covers(gid):
    """Covers picked in PitStop: covers/<id>.png (not covers/<id>.icon.png, an icon taken from the game)."""
    return [p for p in COVERS.glob(gid + ".*") if p.suffix.lower() in COVER_EXTS and p.stem == gid] if COVERS.is_dir() else []


def cover_info(g):
    """(path, 'image' for a full cover or 'icon' to centre) or (None, None)."""
    d = game_dir(g)
    for p in chosen_covers(g["id"]) + [d / n for n in COVER_NAMES]:
        if p.exists():
            return p, "image"
    for p in (COVERS / (g["id"] + ".icon.png"), d / g["icon"] if g.get("icon") else None):
        if p and p.is_file():
            return p, "icon"
    return None, None


def cover_path(g):
    return cover_info(g)[0]


def pick_cover(g):
    """Copies an image the user picks to covers/<id>.<ext>. Returns True if one was set."""
    src = ask_windows("open", file_types=("Images (*.png;*.jpg;*.jpeg;*.webp)",))
    if not src:
        return False
    src = Path(src)
    if src.suffix.lower() not in COVER_EXTS:
        raise ValueError("choisis une image png, jpg ou webp")
    COVERS.mkdir(exist_ok=True)
    dest = COVERS / (g["id"] + src.suffix.lower())
    shutil.copyfile(src, dest.with_suffix(dest.suffix + ".tmp"))
    for old in chosen_covers(g["id"]):
        old.unlink()  # only PitStop's own copy of the previous cover
    os.replace(dest.with_suffix(dest.suffix + ".tmp"), dest)
    return True


MUSIC_NAMES = ("music.wav", "music.mp3", "music.ogg")


def music_path(g):
    """music.wav (or .mp3/.ogg) in the game's folder, else games.json's "music" next to the game folders."""
    d = game_dir(g)
    found = [d / n for n in MUSIC_NAMES] + ([games_root() / g["music"]] if g.get("music") else [])
    return next((p for p in found if p.is_file()), None)


def games_view():
    configured = load_state().get("configured", {})
    out = []
    for g in load_games():
        text = read_text(game_dir(g) / g["config"])
        settings = []
        for s in g["settings"]:
            cur = ini_get(text, s["key"])
            settings.append({**s, "value": s["default"] if cur in (None, "") else cur})
        cover, kind = cover_info(g)
        out.append({
            "id": g["id"], "name": g["name"], "color": g.get("color", "#3a7bd5"),
            "installed": (game_dir(g) / g["exe"]).exists(),
            "configured": bool(configured.get(g["id"])),
            "cover": kind,
            "cover_v": int(cover.stat().st_mtime) if cover else 0,  # new picture, new URL
            "music": music_path(g) is not None,
            "settings": settings,
        })
    return out


def write_ini_keys(g, pairs):
    """pairs: [(section, key, value)]. The file is written only when a value changes."""
    path = game_dir(g) / g["config"]
    text = new = read_text(path)
    for section, key, value in pairs:
        if ini_get(new, key) != value:
            new = ini_set(new, section, key, value)
    if new != text:
        write_text(path, new)


def save_settings(g, values):
    allowed = {s["key"]: s for s in g["settings"]}
    pairs = []
    for key, value in values.items():
        s = allowed.get(key)
        value = str(value)
        if s is None or not re.fullmatch(r"[\w.:+-]{1,40}", value):
            raise ValueError("réglage refusé : %s=%s" % (key, value))
        pairs.append((s.get("section"), key, value))
    write_ini_keys(g, pairs)
    state = load_state()
    state.setdefault("configured", {})[g["id"]] = True
    save_state(state)


def launch_pairs(g):
    """Written at each launch: the default of every key the file lacks (the game gets what PitStop shows)
    and the game's launch_ini (such as no console window)."""
    text = read_text(game_dir(g) / g["config"])
    missing = [(s.get("section"), s["key"], s["default"]) for s in g["settings"] if ini_get(text, s["key"]) in (None, "")]
    return missing + [tuple(x) for x in g.get("launch_ini", [])]


def is_running(exe_name):
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + exe_name, "/NH"], capture_output=True,
                             encoding="oem", errors="replace", creationflags=NO_WINDOW).stdout or ""
        return exe_name.lower() in out.lower()
    except OSError:
        return False


PAD_READY = "Manette Stadia prête"


def start_controller_helper():
    """stadia-vigem turns the Stadia pad into an Xbox pad, for PitStop and every game. Returns a status line."""
    helper = load_library().get("controller_helper")
    if not helper:
        return "Manette : aucun assistant configuré"
    exe = Path(os.path.expandvars(helper))  # games.json can say %USERPROFILE%
    if not exe.exists():
        return "Manette : stadia-vigem introuvable"
    if not is_running(exe.name):
        subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=NO_WINDOW)
    return PAD_READY


# ---------- launch session: PitStop's loading screen hides everything until the game's first picture ----------

READY_TIMEOUT_S = 600  # a first start can build shaders for minutes; past this the game is shown anyway
SETTLE_S = 1.0         # lets the first picture reach the screen before PitStop steps aside
POLL_S = 0.3
SESSION = {"state": "idle"}
SESSION_LOCK = threading.Lock()


def session_update(**kw):
    with SESSION_LOCK:
        SESSION.update(kw)


def session_view():
    with SESSION_LOCK:
        return json.loads(json.dumps(SESSION))


def step(label, status="run"):
    """Adds a line to the loading screen; the line before it, if still running, is done."""
    with SESSION_LOCK:
        steps = SESSION.setdefault("steps", [])
        if steps and steps[-1][1] == "run":
            steps[-1][1] = "done"
        steps.append([label, status])


class LogWatch:
    """Finds a text written to a log after PitStop started the game (the game may truncate or rotate its log)."""

    def __init__(self, path):
        self.path, self.tail, self.found = path, "", False
        st = self._stat()
        self.ino, self.pos = (st.st_ino, st.st_size) if st else (None, 0)

    def _stat(self):
        try:
            return os.stat(self.path)
        except OSError:
            return None

    def seen(self, texts):
        st = self._stat()
        if self.found or st is None:
            return self.found
        if st.st_ino != self.ino or st.st_size < self.pos:
            self.ino, self.pos, self.tail = st.st_ino, 0, ""
        if st.st_size > self.pos:
            try:
                with open(self.path, "rb") as f:
                    f.seek(self.pos)
                    data = f.read(st.st_size - self.pos)
            except OSError:
                return False
            self.pos += len(data)
            chunk = self.tail + data.decode("utf-8", "replace")
            self.found = any(t in chunk for t in texts)
            self.tail = chunk[-512:]
        return self.found


def launch(g):
    with SESSION_LOCK:
        if SESSION.get("state") in ("loading", "playing"):
            raise RuntimeError("un jeu est déjà en cours")
        SESSION.clear()
        SESSION.update(state="loading", id=g["id"], name=g["name"], steps=[], elapsed=0, error=None, reveal=False)
    threading.Thread(target=run_session, args=(g,), daemon=True).start()


def run_session(g):
    try:
        proc, watch = start_game(g)
        reveal_game(g, proc, watch)
    except Exception as e:  # shown on the loading screen
        own = wintools.own_window()
        if own:
            wintools.set_topmost(own, False)
        session_update(state="failed", error=str(e))


def start_game(g):
    d = game_dir(g)
    exe = d / g["exe"]
    step("Vérification des fichiers du jeu")
    if not exe.exists():
        raise FileNotFoundError("fichier du jeu introuvable : %s" % exe)
    if is_running(exe.name):
        raise RuntimeError("%s est déjà lancé" % g["name"])
    step("Application des réglages")
    write_ini_keys(g, launch_pairs(g))
    pad = start_controller_helper()
    step(pad, "done" if pad == PAD_READY else "warn")
    step("Démarrage du jeu")
    watch = LogWatch(d / g["ready_log"]) if g.get("ready_log") else None  # before the game writes to it
    env = {**os.environ, **g.get("env", {})}
    proc = subprocess.Popen([str(exe)], cwd=str(d), env=env, creationflags=NO_WINDOW)  # no console window
    step("Préparation du jeu (shaders, première image)")
    return proc, watch


def wants_fullscreen(g):
    """The game's own setting asks for fullscreen (games.json: "fullscreen_if": [key, [values]])."""
    if not g.get("fullscreen_if"):
        return False
    key, values = g["fullscreen_if"]
    return ini_get(read_text(game_dir(g) / g["config"]), key) in values


EXIT_GRACE_S = 15  # time the game's processes get to close before PitStop stops them


def live_tree(proc):
    """The game's process and the processes it started, those still running."""
    tree = wintools.process_tree(proc.pid)  # still finds the children of a process that has ended
    return tree if proc.poll() is None else tree - {proc.pid}


def close_leftovers(g, proc):
    """The game went back to its own start screen (MKW after Close game): PitStop is that screen, so close it."""
    end = time.monotonic() + EXIT_GRACE_S
    while live_tree(proc) and time.monotonic() < end:
        wintools.close_windows(live_tree(proc))  # the start screen, as soon as it opens
        time.sleep(POLL_S)
    wintools.terminate(live_tree(proc), game_dir(g))


def reveal_game(g, proc, watch):
    ico, label = str(BUNDLE / "pitstop.ico"), "PitStop · " + g["name"]
    own = wintools.own_window()
    full = wants_fullscreen(g)  # some ports open a window even when told fullscreen: PitStop finishes the job
    t0, hwnd, ready = time.monotonic(), None, watch is None
    while proc.poll() is None:
        hwnd = wintools.main_window(proc.pid) or hwnd
        if hwnd:
            wintools.dress(hwnd, label, ico)
            if full:
                wintools.make_fullscreen(hwnd)  # behind the loading screen, so the resize is not seen
        ready = ready or watch.seen(g.get("ready_text", []))
        elapsed = time.monotonic() - t0
        session_update(elapsed=int(elapsed))
        if (hwnd and ready) or session_view().get("reveal") or elapsed > READY_TIMEOUT_S:
            break
        if own:
            wintools.set_topmost(own, True)  # over the console and the recomp's own start-up screen
        time.sleep(POLL_S)
    if proc.poll() is not None:
        raise RuntimeError("%s s'est fermé pendant le chargement (code %s)" % (g["name"], proc.returncode))
    time.sleep(SETTLE_S)
    step("C'est parti !", "done")
    hwnd = wintools.main_window(proc.pid) or hwnd
    if own:
        wintools.set_topmost(own, False)
    if hwnd:
        if full:
            wintools.make_fullscreen(hwnd)
        wintools.bring_front(hwnd)
    if WINDOW is not None:
        WINDOW.hide()  # off the taskbar too: one button only, the game with PitStop's icon and name
    session_update(state="playing")
    bye = LogWatch(watch.path) if watch and g.get("exit_text") else None
    while True:
        pids = live_tree(proc)  # "Restart game" goes on in a new process: still this session
        if not pids:
            break
        if bye and bye.seen(g["exit_text"]):
            close_leftovers(g, proc)
            break
        for h, _, _ in wintools.windows_of(pids):  # the game may set its own title again
            wintools.dress(h, label, ico)
        time.sleep(2)
    session_update(state="ended")
    if WINDOW is not None:
        WINDOW.show()
    own = wintools.own_window()
    if own:
        wintools.bring_front(own)


# ---------- http ----------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.path = self.path.split("?", 1)[0]  # /cover/mkw?v=123 is /cover/mkw
        if self.path in ("/", "/index.html"):
            return self._send(200, (BUNDLE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/games":
            return self._send(200, games_view())
        if self.path == "/api/root":
            return self._send(200, {"root": str(games_root())})
        if self.path == "/api/session":
            return self._send(200, session_view())
        if self.path.startswith("/cover/"):
            g = find_game(self.path[len("/cover/"):])
            p = cover_path(g) if g else None
            if p:
                return self._send(200, p.read_bytes(), MIME.get(p.suffix.lower(), "application/octet-stream"))
        if self.path.startswith("/music/"):
            g = find_game(self.path[len("/music/"):])
            p = music_path(g) if g else None
            if p:
                return self._send_file_range(p)
        self._send(404, {"error": "not found"})

    def _send_file_range(self, path):
        """Audio needs byte ranges to loop and seek."""
        size = path.stat().st_size
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        start, end = 0, size - 1
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", MIME.get(path.suffix.lower(), "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if m:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 16, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionError, OSError):
            pass  # the page switched tracks mid-download

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/quit":
                self._send(200, {"ok": True})
                if WINDOW is not None:
                    WINDOW.destroy()  # closing the window ends main(), which stops the server
                else:
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if self.path == "/api/session/reveal":  # "show the game now" on the loading screen
                session_update(reveal=True)
                return self._send(200, {"ok": True})
            if self.path == "/api/fullscreen":
                if WINDOW is not None:
                    WINDOW.toggle_fullscreen()
                return self._send(200, {"ok": True})
            if self.path == "/api/pick-root":
                folder, found = pick_games_root()
                return self._send(200, {"folder": folder, "found": found})
            g = find_game(body.get("id", ""))
            if not g:
                return self._send(404, {"error": "jeu inconnu"})
            if self.path == "/api/save":
                save_settings(g, body.get("values", {}))
                return self._send(200, {"ok": True})
            if self.path == "/api/launch":
                if body.get("values"):
                    save_settings(g, body["values"])
                launch(g)
                return self._send(200, {"ok": True})
            if self.path == "/api/pick-cover":
                return self._send(200, {"changed": pick_cover(g)})
            self._send(404, {"error": "not found"})
        except Exception as e:  # shown to the user on screen
            self._send(500, {"error": str(e)})


def main():
    global WINDOW
    server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PITSTOP_PORT", 0))), Handler)
    url = "http://127.0.0.1:%d/" % server.server_address[1]
    if "--no-window" in sys.argv:  # for testing
        if sys.stdout:  # None in the windowless exe
            print(url, flush=True)
        server.serve_forever()
        return
    threading.Thread(target=server.serve_forever, daemon=True).start()
    start_controller_helper()
    try:
        import webview  # PitStop's own window, drawn by Windows' WebView2 (no browser)
        os.environ.setdefault("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "--autoplay-policy=no-user-gesture-required")
        WINDOW = webview.create_window("PitStop", url, fullscreen="--windowed" not in sys.argv,
                                       width=1600, height=900, background_color="#0d0f14")
        webview.start(gui="edgechromium", private_mode=False,
                      storage_path=str(Path(os.environ.get("LOCALAPPDATA", APP_DIR)) / "PitStop"))
    except Exception as e:  # WebView2 missing or broken: say it, do not open a browser
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, "PitStop n'a pas pu ouvrir sa fenêtre :\n%s\n\n"
                                         "Installe « Microsoft Edge WebView2 Runtime » puis relance PitStop." % e,
                                         "PitStop", 0x10)
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
