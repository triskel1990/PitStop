"""Self-check: python -I test_pitstop.py  (works on copies, never on the real game files)"""
import shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pitstop as p

games = p.load_games()
tmp = Path(tempfile.mkdtemp())
for g in games:
    src = p.game_dir(g) / g["config"]
    text = p.read_text(src)
    # writing every current value back changes nothing
    same = text
    for s in g["settings"]:
        v = p.ini_get(text, s["key"])
        if v not in (None, ""):
            same = p.ini_set(same, s.get("section"), s["key"], v)
    assert same == text, g["id"] + ": no-op write changed the file"
    # every choice round-trips and touches one line only
    for s in g["settings"]:
        for _, val in s["choices"]:
            out = p.ini_set(text, s.get("section"), s["key"], val)
            assert p.ini_get(out, s["key"]) == val, (g["id"], s["key"], val)
            assert abs(len(out.splitlines()) - len(text.splitlines())) <= 1
    print(g["id"], "ok", len(g["settings"]), "settings")

# missing key goes into its section, missing section is created, flat files append
t = "[display]\nframegen = 3\n\n[ui]\nshell = native\n"
t2 = p.ini_set(t, "display", "hdr", "off")
assert t2 == "[display]\nframegen = 3\nhdr = off\n\n[ui]\nshell = native\n", repr(t2)
assert p.ini_set("a=1", None, "b", "2") == "a=1\nb=2\n"
assert "[new]\nk = v\n" in p.ini_set("x = 1\n", "new", "k", "v")
assert p.ini_get("# fps = 30\nfps = 60\n", "fps") == "60"  # commented lines are ignored
assert p.ini_set("a = 1\r\nb = 2\r\n", None, "b", "3") == "a = 1\r\nb = 3\r\n"  # CRLF kept
print("all ok")

# cover picking: copies to covers/<id>.<ext>, replaces the previous pick, keeps the .icon.png
covers = tmp / "covers"; covers.mkdir()
(covers / "mkw.icon.png").write_bytes(b"icon")
p.COVERS = covers
for name, data in (("a.jpg", b"first"), ("b.png", b"second")):
    (tmp / name).write_bytes(data)
    p.ask_windows = lambda *a, _n=name, **k: str(tmp / _n)
    assert p.pick_cover({"id": "mkw"}) is True
assert sorted(f.name for f in covers.iterdir()) == ["mkw.icon.png", "mkw.png"], list(covers.iterdir())
assert (covers / "mkw.png").read_bytes() == b"second"
p.ask_windows = lambda *a, **k: None
assert p.pick_cover({"id": "mkw"}) is False  # cancelled: nothing changes
print("covers ok")

# back to the game's own start screen: the window it opens from an ended process is closed, others are left alone
import subprocess, time
(tmp / "sleeper.py").write_text("import time; time.sleep(60)\n")
(tmp / "spawner.py").write_text("import subprocess, sys\nprint(subprocess.Popen([sys.executable, sys.argv[1]]).pid, flush=True)\n")
spawner = subprocess.Popen([sys.executable, str(tmp / "spawner.py"), str(tmp / "sleeper.py")],  # like MKW: starts a process, ends
                           stdout=subprocess.PIPE, text=True)
orphan = int(spawner.stdout.readline())
spawner.wait()
assert orphan in p.live_tree(spawner), "an ended process's children are still found"
p.EXIT_GRACE_S = 1
p.game_dir = lambda g: tmp  # python.exe is not in this folder: nothing may be stopped
p.close_leftovers({}, spawner)
assert orphan in p.live_tree(spawner), "a program outside the game's folder was stopped"
p.game_dir = lambda g: Path(sys.executable).parent
p.close_leftovers({}, spawner)
time.sleep(0.5)
assert not p.live_tree(spawner), "the leftover process is still running"
print("leftovers ok")

# music: music.wav in the game's folder wins over games.json's file next to the game folders
gdir = tmp / "game"; gdir.mkdir()
(tmp / "Theme.wav").write_bytes(b"x")
p.game_dir, p.games_root = (lambda g: gdir), (lambda: tmp)
assert p.music_path({"music": "Theme.wav"}) == tmp / "Theme.wav"
(gdir / "music.ogg").write_bytes(b"x")
assert p.music_path({"music": "Theme.wav"}) == gdir / "music.ogg"
assert p.music_path({}) == gdir / "music.ogg"
(gdir / "music.ogg").unlink()
assert p.music_path({}) is None  # default sound
print("music ok")
