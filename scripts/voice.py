#!/usr/bin/env python3
"""voice-cmc: Claude Code tells you, out loud, which session finished or needs you.

As a hook:  voice.py hook        (reads the hook JSON from stdin, never blocks Claude)
As a CLI:   voice.py help        (on, off, snooze, voice, voices, volume, rate, ...)

Standard library only. The default engine needs the `edge-tts` package.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

WINDOWS = os.name == "nt"
MAX_PLAY_SECONDS = 600
OFFLINE_VOICES = {"pt": "pt_BR-faber-medium", "en": "en_US-ljspeech-medium"}
CACHE_LIMIT = 200  # audio files kept on disk
LOCK_NAME = "speaking.lock"
EFFECTS = {  # ffmpeg audio filters, applied while playing
    "none": "",
    "butler": "aresample=24000,asetrate=22080,aresample=24000,atempo=1.04,highpass=f=80,"
              "bass=g=2:f=140,aecho=0.9:0.5:22:0.16,alimiter=limit=0.95",
}

DEFAULTS = {
    "enabled": True,
    "snooze_until": 0,
    "quiet_hours": "",  # "22:00-08:00"; may cross midnight
    "events": {"stop": True, "permission": True},
    "language": "en",  # phrases: en | pt
    "name": "",  # how the voice calls you; empty = no name
    "engine": "edge",  # edge | piper | system | command
    "voice": "en-US-AndrewNeural",
    "volume": 100,  # 0-100
    "rate": 0,  # -50..100, percent
    "effect": "none",  # none | butler (deeper, with a touch of room)
    "pronunciations": {},  # {"written": "spoken"}
    "command": [],  # engine "command": argv with {text} {voice} {out}
    "health_url": "",  # engine "command": must answer before the command runs
    "fallback_voice": "",  # edge voice used when the command engine is unavailable
}

PHRASES = {
    "en": {
        "stop": "{name}{title} is ready.",
        "permission": "{name}{title} needs your permission.",
        "test": "{name}this is how I sound.",
        "on": "Voice on.",
        "off": "Voice off.",
    },
    "pt": {
        "stop": "{name}a sessão {title} ficou pronta.",
        "permission": "{name}a sessão {title} precisa da sua autorização.",
        "test": "{name}esta é a minha voz.",
        "on": "Voz ligada.",
        "off": "Voz desligada.",
    },
}


# ---------------------------------------------------------------- config

def home() -> Path:
    if os.environ.get("VOICE_CMC_HOME"):
        return Path(os.environ["VOICE_CMC_HOME"])
    base = os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"
    return Path(base) / "voice-cmc"


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))
    try:
        saved = json.loads((home() / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return cfg
    if isinstance(saved, dict):
        events = saved.pop("events", None)
        cfg.update({k: v for k, v in saved.items() if k in DEFAULTS})
        if isinstance(events, dict):
            cfg["events"].update(events)
    return cfg


def save_config(cfg: dict) -> None:
    home().mkdir(parents=True, exist_ok=True)
    tmp = home() / "config.json.tmp"
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, home() / "config.json")


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    if not (0 <= int(h) <= 23 and 0 <= int(m) <= 59):
        raise ValueError(hhmm)
    return int(h) * 60 + int(m)


def in_quiet_hours(spec: str, now: datetime) -> bool:
    if not spec:
        return False
    try:
        start, end = (_minutes(p) for p in spec.split("-"))
    except ValueError:
        return False
    t = now.hour * 60 + now.minute
    return start <= t < end if start <= end else t >= start or t < end


def silent_reason(cfg: dict, event: str = "") -> str:
    """Why the voice must stay quiet right now. Empty string = may speak."""
    if not cfg["enabled"]:
        return "turned off"
    if time.time() < cfg["snooze_until"]:
        return f"snoozed until {datetime.fromtimestamp(cfg['snooze_until']):%H:%M}"
    if in_quiet_hours(cfg["quiet_hours"], datetime.now()):
        return f"quiet hours ({cfg['quiet_hours']})"
    if event and not cfg["events"].get(event, True):
        return f"event '{event}' is off"
    return ""


# ---------------------------------------------------------------- text

def session_title(transcript: str, cwd: str) -> str:
    """The title shown in the app; falls back to the folder (or worktree) name."""
    title = ""
    try:
        with open(transcript, encoding="utf-8", errors="ignore") as f:
            for line in f:
                if '"custom-title"' in line:
                    try:
                        title = json.loads(line).get("customTitle") or title
                    except ValueError:
                        pass
    except OSError:
        pass
    if not title and cwd:
        parts = [p for p in re.split(r"[\\/]", cwd) if p]
        title = parts[-1] if parts else ""
        if "worktrees" in parts:
            title = re.sub(r"-[0-9a-f]{6}$", "", title).replace("-", " ")
    return title.strip()[:80] or "session"


def clean(text: str, pronunciations: dict | None = None) -> str:
    text = re.sub(r"\(fork\)", " ", text, flags=re.I)
    text = re.sub(r"[*`_#|<>\[\]{}@~^]", " ", text)
    text = re.sub(r"[\U00010000-\U0010ffff☀-➿️]", " ", text)  # emoji
    text = re.sub(r"\s+[-–—]+\s+", ", ", text)
    for written, spoken in (pronunciations or {}).items():
        text = re.sub(rf"(?<!\w){re.escape(written)}(?!\w)", lambda _: spoken, text, flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"\s+([,.;:!?])", r"\1", text)).strip()


def phrase(cfg: dict, key: str, title: str = "") -> str:
    book = PHRASES.get(str(cfg["language"])[:2], PHRASES["en"])
    name = f"{cfg['name']}, " if cfg["name"] else ""
    text = clean(book[key].format(name=name, title=title), cfg["pronunciations"])
    return text[:1].upper() + text[1:]


# ---------------------------------------------------------------- audio

def _run(cmd: list, timeout: float) -> bool:
    flags = {"creationflags": 0x08000000} if WINDOWS else {}  # no console window
    try:
        return subprocess.run(cmd, timeout=timeout, stdin=subprocess.DEVNULL,
                              capture_output=True, **flags).returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def edge_command() -> list:
    """edge-tts from this Python or, when it lives in another one, from the PATH."""
    exe = None if importlib.util.find_spec("edge_tts") else shutil.which("edge-tts")
    return [exe] if exe else [sys.executable, "-m", "edge_tts"]


def _healthy(url: str) -> bool:
    if not url:
        return True
    try:
        with urllib.request.urlopen(url, timeout=3):
            return True
    except (OSError, ValueError):
        return False


def installed_models() -> list:
    """Offline (Piper) voices on this machine."""
    return sorted(m.stem for m in (home() / "models").glob("*.onnx") if m.with_name(m.name + ".json").exists())


def engine_for(voice: str, current: str) -> str:
    if voice.endswith("Neural"):
        return "edge"
    return "piper" if voice in installed_models() else current


def _options(cfg: dict) -> list:
    """(engine, voice) pairs, best first. The offline voice, when installed, is the safety net."""
    options = []
    if cfg["engine"] != "command" or (cfg["command"] and _healthy(cfg["health_url"])):
        options.append((cfg["engine"], cfg["voice"]))
    if cfg.get("strict"):  # a sample must be the voice that was asked for
        return options
    if cfg["engine"] == "command" and cfg["fallback_voice"]:
        options.append(("edge", cfg["fallback_voice"]))
    if cfg["engine"] != "piper":
        options += [("piper", m) for m in installed_models() if m[:2] == str(cfg["language"])[:2]][:1]
    return options


def synthesize(cfg: dict, text: str) -> Path | None:
    """Create (or reuse) the audio file for this text. None = no engine could do it."""
    for engine, voice in _options(cfg):
        audio = _synthesize_with(cfg, engine, voice, text)
        if audio:
            return audio
    return None


def _synthesize_with(cfg: dict, engine: str, voice: str, text: str) -> Path | None:
    cache = home() / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(f"{engine}|{voice}|{cfg['rate']}|{cfg['command']}|{text}".encode()).hexdigest()[:32]
    out = cache / f"{key}.{'mp3' if engine == 'edge' else 'wav'}"
    if out.exists():
        os.utime(out)
        return out
    part = out.with_name(f"part-{os.getpid()}-{out.name}")
    if engine == "edge":
        cmd = [*edge_command(), "--voice", voice, f"--rate={cfg['rate']:+d}%",
               f"--text={text}", "--write-media", str(part)]
    elif engine == "piper":
        cmd = [sys.executable, "-m", "piper", "-m", str(home() / "models" / f"{voice}.onnx"),
               "--length-scale", f"{100 / (100 + cfg['rate']):.2f}", "-f", str(part), "--", text]
    else:
        values = {"{text}": text, "{voice}": voice, "{out}": str(part)}
        cmd = [values.get(arg, arg) for arg in cfg["command"]]
    ok = _run(cmd, 180) and part.exists() and part.stat().st_size > 500
    if not ok:
        part.unlink(missing_ok=True)
        return None
    os.replace(part, out)
    for old in sorted(cache.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)[CACHE_LIMIT:]:
        old.unlink(missing_ok=True)
    return out


def player_command(audio: Path, volume: int, effect: str = "none") -> list | None:
    sound = EFFECTS.get(effect, "")
    if shutil.which("ffplay"):
        return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(volume),
                *(["-af", sound] if sound else []), str(audio)]
    if shutil.which("mpv"):
        return ["mpv", "--no-video", "--really-quiet", f"--volume={volume}",
                *([f"--af=lavfi=[{sound}]"] if sound else []), str(audio)]
    if shutil.which("afplay"):
        return ["afplay", "-v", f"{volume / 100:.2f}", str(audio)]
    return None


def system_command(cfg: dict, text_file: Path) -> list | None:
    """The operating system's own offline voice. Text travels in a file, never in a command line."""
    if WINDOWS:
        script = ("Add-Type -AssemblyName System.Speech;"
                  "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                  f"$s.Volume={int(cfg['volume'])};$s.Rate={max(-10, min(10, int(cfg['rate']) // 10))};"
                  "if($env:VH_VOICE){try{$s.SelectVoice($env:VH_VOICE)}catch{}};"
                  "$s.Speak([IO.File]::ReadAllText($env:VH_TEXT))")
        return ["powershell", "-NoProfile", "-NonInteractive", "-Command", script]
    if shutil.which("say"):
        rate = str(int(175 * (1 + cfg["rate"] / 100)))
        return ["say", "-r", rate, "-f", str(text_file)]
    for exe in ("espeak-ng", "espeak"):
        if shutil.which(exe):
            return [exe, "-v", str(cfg["language"]), "-a", str(int(cfg["volume"] * 2)),
                    "-s", str(int(175 * (1 + cfg["rate"] / 100))), "-f", str(text_file)]
    return None


def play(cfg: dict, text: str) -> tuple[bool, str]:
    if cfg["engine"] == "system":
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "text.txt"
            file.write_text(text, encoding="utf-8")
            cmd = system_command(cfg, file)
            if not cmd:
                return False, "no system voice found (install espeak-ng)"
            # an edge voice id ("en-US-AndrewNeural") means nothing to the system engine
            os.environ["VH_VOICE"] = "" if cfg["voice"].endswith("Neural") else cfg["voice"]
            os.environ["VH_TEXT"] = str(file)
            return (True, "") if _run(cmd, MAX_PLAY_SECONDS) else (False, "system voice failed")
    audio = synthesize(cfg, text)
    if not audio:
        return False, "could not create the audio (run: voice.py doctor)"
    # a voice from your own program is played as it is
    cmd = player_command(audio, int(cfg["volume"]), "none" if cfg["engine"] == "command" else cfg["effect"])
    if not cmd:
        return False, "no audio player found (install ffmpeg or mpv)"
    return (True, "") if _run(cmd, MAX_PLAY_SECONDS) else (False, "playback failed")


def speak(cfg: dict, text: str) -> tuple[bool, str]:
    """One voice at a time across every session, guarded by a lock file."""
    home().mkdir(parents=True, exist_ok=True)
    lock = home() / LOCK_NAME
    deadline = time.time() + MAX_PLAY_SECONDS
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - lock.stat().st_mtime > MAX_PLAY_SECONDS + 180:
                    lock.unlink()  # left behind by a dead process
                    continue
            except OSError:
                pass
            if time.time() > deadline:
                return False, "another voice held the lock for too long"
            time.sleep(0.3)
    try:
        ok, error = play(cfg, text)
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)
    log("ok" if ok else f"FAILED: {error}", text)
    return ok, error


def log(result: str, text: str) -> None:
    file = home() / "voice.log"
    try:
        lines = file.read_text(encoding="utf-8").splitlines()[-499:] if file.exists() else []
        lines.append(f"{datetime.now():%Y-%m-%d %H:%M}\t{result}\t{text}")
        file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------- hook

def event_of(data: dict) -> str:
    name = data.get("hook_event_name")
    if name == "Stop":
        return "" if data.get("stop_hook_active") else "stop"
    if name == "Notification":
        kind = data.get("notification_type") or ""
        if kind == "permission_prompt" or (not kind and "permission" in (data.get("message") or "").lower()):
            return "permission"
    return ""  # idle reminders would only repeat "ready"


def run_hook(stdin_text: str) -> None:
    try:
        data = json.loads(stdin_text or "{}")
    except ValueError:
        return
    event = event_of(data) if isinstance(data, dict) else ""
    cfg = load_config()
    if not event or silent_reason(cfg, event):
        return
    title = session_title(data.get("transcript_path") or "", data.get("cwd") or "")
    flags = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "_say", event, title],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags)


# ---------------------------------------------------------------- commands

HELP = """voice-cmc commands
  panel                      open the settings page in the browser
  status                     what is on, which voice, why it is quiet
  on | off                   turn every announcement on or off
  toggle                     switch between on and off, and say which
  shortcuts                  put "on/off" and "panel" shortcuts on the desktop
  snooze 30m | 2h | end      stay quiet for a while
  quiet 22:00-08:00 | off    quiet hours, every day
  event stop|permission on|off
  voices [filter]            list voices (example: voices pt-BR)
  voice <id>                 switch voice and hear it
  offline [voice]            download (about 60 MB) and use a voice that needs no internet
  engine edge|piper|system|command
  effect none|butler         change the character of the voice
  volume 0-100               rate -50..100
  language en|pt             name <what to call you> | name off
  say <text>                 speak a text now
  pronounce <word> = <how it sounds>     (empty right side removes it)
  test | log | doctor"""


def bounded(value: str, low: int, high: int, label: str) -> int:
    try:
        n = int(value.rstrip("%"))
    except ValueError:
        n = low - 1
    if not low <= n <= high:
        raise SystemExit(f"{label} must be a number from {low} to {high}")
    return n


def status(cfg: dict) -> str:
    reason = silent_reason(cfg)
    events = ", ".join(f"{k} {'on' if v else 'off'}" for k, v in cfg["events"].items())
    return "\n".join([
        f"Voice:    {'QUIET: ' + reason if reason else 'ON'}",
        f"Speaks:   {events}",
        f"Voice id: {cfg['voice']} ({cfg['engine']})",
        f"Volume:   {cfg['volume']}   Rate: {cfg['rate']:+d}%",
        f"Language: {cfg['language']}   Name: {cfg['name'] or '-'}",
        f"Quiet hours: {cfg['quiet_hours'] or 'none'}",
        f"Config:   {home() / 'config.json'}",
    ])


def doctor(cfg: dict) -> str:
    has_edge = _run([*edge_command(), "--version"], 20)
    player = next((p for p in ("ffplay", "mpv", "afplay") if shutil.which(p)), None)
    rows = [f"python    {sys.version.split()[0]}  {sys.executable}",
            f"edge-tts  {'ok' if has_edge else f'MISSING: {sys.executable} -m pip install edge-tts'}",
            f"offline   {', '.join(installed_models()) or 'none (optional: voice.py offline)'}",
            f"player    {player or 'MISSING: install ffmpeg or mpv'}"]
    if cfg["engine"] == "command":
        rows.append(f"command   {'set' if cfg['command'] else 'MISSING in config.json'}, "
                    f"service {'up' if _healthy(cfg['health_url']) else 'DOWN'}")
    return "\n".join(rows)


def desktop_dir() -> Path:
    if sys.platform == "win32":
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "[Environment]::GetFolderPath('Desktop')"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        if out:
            return Path(out)
    elif shutil.which("xdg-user-dir"):
        out = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True).stdout.strip()
        if out:
            return Path(out)
    return Path.home() / "Desktop"


def make_shortcuts(folder: Path | None = None) -> list:
    """Desktop shortcuts: 'Voice on-off' (toggle) and 'Voice panel'. Returns the files made."""
    folder = folder or desktop_dir()
    folder.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).resolve()
    items = [("Voice on-off", "toggle"), ("Voice panel", "panel")]
    made = []
    if sys.platform == "win32":
        exe = Path(sys.executable)
        quiet = exe.with_name("pythonw.exe") if exe.with_name("pythonw.exe").exists() else exe
        for label, cmd in items:
            link = folder / f"{label}.lnk"
            ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:VC_LINK);"
                  "$s.TargetPath=$env:VC_EXE;$s.Arguments=$env:VC_ARGS;$s.Save()")
            env = {**os.environ, "VC_LINK": str(link), "VC_EXE": str(quiet), "VC_ARGS": f'"{script}" {cmd}'}
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, check=True, timeout=30)
            made.append(link)
    elif sys.platform == "darwin":
        for label, cmd in items:
            path = folder / f"{label}.command"
            path.write_text(f'#!/bin/sh\n"{sys.executable}" "{script}" {cmd}\n', encoding="utf-8")
            path.chmod(0o755)
            made.append(path)
    else:
        for label, cmd in items:
            path = folder / f"{label.replace(' ', '-').lower()}.desktop"
            path.write_text("[Desktop Entry]\nType=Application\nTerminal=false\n"
                            f"Name={label}\nExec=\"{sys.executable}\" \"{script}\" {cmd}\n", encoding="utf-8")
            path.chmod(0o755)
            made.append(path)
    return made


def cli(args: list) -> str:
    cfg = load_config()
    cmd, rest = (args[0].lower(), args[1:]) if args else ("status", [])
    arg = " ".join(rest).strip()

    def saved(message: str) -> str:
        save_config(cfg)
        return message

    def need() -> str:
        if not arg:
            raise SystemExit(f"'{cmd}' needs a value.\n\n{HELP}")
        return arg

    if cmd == "status":
        return status(cfg)
    if cmd in ("on", "off"):
        cfg["enabled"] = cmd == "on"
        cfg["snooze_until"] = 0
        return saved(f"Voice {cmd.upper()}")
    if cmd == "toggle":
        cfg["enabled"] = not cfg["enabled"]
        cfg["snooze_until"] = 0
        save_config(cfg)
        said = phrase(cfg, "on" if cfg["enabled"] else "off")
        speak(cfg, said)  # spoken confirmation: the shortcut has no window
        return said
    if cmd == "shortcuts":
        return "\n".join(str(path) for path in make_shortcuts())
    if cmd == "snooze":
        if need().lower() in ("end", "off"):
            cfg["snooze_until"] = 0
            return saved("Snooze ended")
        m = re.fullmatch(r"(\d{1,4})\s*(m|min|h)?", arg.lower())
        if not m:
            raise SystemExit("use: snooze 30m, snooze 2h or snooze end")
        cfg["snooze_until"] = int(time.time()) + int(m[1]) * (3600 if m[2] == "h" else 60)
        return saved(f"Quiet until {datetime.fromtimestamp(cfg['snooze_until']):%Y-%m-%d %H:%M}")
    if cmd == "quiet":
        if need().lower() == "off":
            cfg["quiet_hours"] = ""
            return saved("Quiet hours off")
        try:
            start, end = arg.replace(" ", "").split("-")
            _minutes(start), _minutes(end)
        except ValueError:
            raise SystemExit("use: quiet 22:00-08:00 or quiet off")
        cfg["quiet_hours"] = f"{start}-{end}"
        return saved(f"Quiet hours: {cfg['quiet_hours']}")
    if cmd == "event":
        if len(rest) != 2 or rest[0] not in cfg["events"] or rest[1] not in ("on", "off"):
            raise SystemExit("use: event stop|permission on|off")
        cfg["events"][rest[0]] = rest[1] == "on"
        return saved(f"{rest[0]}: {rest[1]}")
    if cmd == "voices":
        done = subprocess.run([*edge_command(), "--list-voices"], capture_output=True,
                              text=True, encoding="utf-8", timeout=60)
        if done.returncode:
            raise SystemExit("could not list voices; run: voice.py doctor")
        want = arg or {"pt": "pt-BR", "en": "en-US"}.get(str(cfg["language"])[:2], "")
        rows = [r for r in done.stdout.splitlines() if "Neural" in r and want.lower() in r.lower()]
        return "\n".join(rows) or f"no voice matches '{want}'"
    if cmd == "voice":
        new = {**cfg, "voice": need(), "engine": engine_for(arg, cfg["engine"]), "strict": True}
        ok, error = speak(new, phrase(new, "test"))  # a voice that cannot speak is never saved
        if not ok:
            raise SystemExit(f"kept {cfg['voice']}: {error}")
        cfg = load_config()  # the sample takes seconds; keep anything changed meanwhile
        cfg.update(voice=new["voice"], engine=new["engine"])
        save_config(cfg)
        return f"Voice: {cfg['voice']}"
    if cmd == "offline":
        model = arg or OFFLINE_VOICES.get(str(cfg["language"])[:2], OFFLINE_VOICES["en"])
        if not re.fullmatch(r"[a-z]{2,3}_[A-Z]{2}-\w+-(x_low|low|medium|high)", model):
            raise SystemExit("a voice looks like pt_BR-faber-medium; see https://rhasspy.github.io/piper-samples")
        if not importlib.util.find_spec("piper"):
            raise SystemExit(f"first run: {sys.executable} -m pip install piper-tts")
        if model not in installed_models():
            folder = home() / "models"
            folder.mkdir(parents=True, exist_ok=True)
            if not _run([sys.executable, "-m", "piper.download_voices", "--download-dir", str(folder), model], 900) \
                    or model not in installed_models():
                (folder / f"{model}.onnx").unlink(missing_ok=True)  # never keep half a download
                raise SystemExit(f"could not download {model}")
        return cli(["voice", model])
    if cmd == "engine":
        if need() not in ("edge", "piper", "system", "command"):
            raise SystemExit("use: engine edge|piper|system|command")
        cfg["engine"] = arg
        return saved(f"Engine: {arg}")
    if cmd == "effect":
        if need() not in EFFECTS:
            raise SystemExit(f"use: effect {'|'.join(EFFECTS)}")
        cfg["effect"] = arg
        return saved(f"Effect: {arg}")
    if cmd == "volume":
        cfg["volume"] = bounded(need(), 0, 100, "volume")
        return saved(f"Volume: {cfg['volume']}")
    if cmd == "rate":
        cfg["rate"] = bounded(need(), -50, 100, "rate")
        return saved(f"Rate: {cfg['rate']:+d}%")
    if cmd == "language":
        if need()[:2].lower() not in PHRASES:
            raise SystemExit(f"languages: {', '.join(PHRASES)}")
        cfg["language"] = arg[:2].lower()
        return saved(f"Language: {cfg['language']}  (pick a matching voice with: voices)")
    if cmd == "name":
        cfg["name"] = "" if need().lower() == "off" else arg
        return saved(f"Name: {cfg['name'] or '-'}")
    if cmd == "pronounce":
        if "=" not in need():
            raise SystemExit("use: pronounce word = how it sounds")
        word, sound = (p.strip() for p in arg.split("=", 1))
        if not word:
            raise SystemExit("use: pronounce word = how it sounds")
        if sound:
            cfg["pronunciations"][word] = sound
        else:
            cfg["pronunciations"].pop(word, None)
        return saved(f"{word} -> {sound or '(removed)'}")
    if cmd in ("say", "test"):
        ok, error = speak(cfg, clean(need(), cfg["pronunciations"]) if cmd == "say" else phrase(cfg, "test"))
        if not ok:
            raise SystemExit(error)
        return "Spoken"
    if cmd == "log":
        try:
            return "\n".join((home() / "voice.log").read_text(encoding="utf-8").splitlines()[-15:])
        except OSError:
            return "nothing spoken yet"
    if cmd == "doctor":
        return doctor(cfg)
    if cmd in ("help", "-h", "--help"):
        return HELP
    raise SystemExit(f"unknown command '{cmd}'\n\n{HELP}")


def main() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if args[:1] == ["hook"]:
        try:
            run_hook(sys.stdin.read())
        except Exception as error:  # a notifier must never get in Claude's way
            log(f"HOOK ERROR: {error!r}", "")
        return
    if args[:1] == ["_say"] and len(args) == 3:
        cfg = load_config()
        if not silent_reason(cfg, args[1]):
            speak(cfg, phrase(cfg, args[1], args[2]))
        return
    if args[:1] == ["panel"]:
        import panel
        panel.run(open_browser="--no-open" not in args)
        return
    print(cli(args))


if __name__ == "__main__":
    sys.modules["voice"] = sys.modules["__main__"]  # panel.py imports this same module
    main()
