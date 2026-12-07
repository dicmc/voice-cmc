"""Local settings panel: `voice.py panel` opens it in the browser.

Listens on 127.0.0.1 only and every request needs a random token, so neither another machine nor a
web page open in the same browser can use it. It closes by itself a few minutes after the tab does.
"""
import hmac
import json
import os
import secrets
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import voice

IDLE_SECONDS = 300  # background tabs are throttled to about one ping a minute
# "engine" and the external command stay out: the panel never decides which program runs
ALLOWED = {"on", "off", "snooze", "quiet", "event", "voice", "volume", "rate", "effect", "language", "name",
           "pronounce", "say", "test"}


class Panel:
    """What the page talks to. Installations with extra voices or commands subclass it."""
    hidden: list = []  # ids of page sections to hide
    extra_voices: list = []  # [{"id", "label"}] shown first

    def __init__(self):
        self._voices = None

    def command(self, args: list) -> str:
        return voice.cli(args)

    def current_voice(self) -> str:
        return voice.load_config()["voice"]

    def why_quiet(self) -> str:
        return voice.silent_reason(voice.load_config())

    def history(self) -> list:
        try:
            lines = (voice.home() / "voice.log").read_text(encoding="utf-8").splitlines()[-8:]
        except OSError:
            return []
        return [dict(zip(("when", "result", "text"), line.split("\t"))) for line in reversed(lines)]

    def try_voice(self, voice_id: str) -> None:
        cfg = {**voice.load_config(), "voice": voice_id}
        cfg["engine"] = voice.engine_for(voice_id, cfg["engine"])
        self.sample(cfg)

    @staticmethod
    def sample(cfg: dict) -> None:
        ok, error = voice.speak({**cfg, "strict": True}, voice.phrase(cfg, "test"))
        if not ok:
            raise SystemExit(error)

    def voices(self) -> list:
        offline = [{"id": m, "label": m.split("-")[1].capitalize(), "group": "offline"}
                   for m in voice.installed_models()]
        if self._voices is None:
            flags = {"creationflags": 0x08000000} if voice.WINDOWS else {}
            try:
                out = subprocess.run([*voice.edge_command(), "--list-voices"], capture_output=True, text=True,
                                     encoding="utf-8", timeout=30, **flags).stdout
            except (OSError, subprocess.TimeoutExpired):
                out = ""
            rows = [r.split() for r in out.splitlines() if "Neural" in r]
            found = [{"id": r[0], "label": r[0].split("-")[-1].replace("MultilingualNeural", "").replace("Neural", ""),
                      "locale": "-".join(r[0].split("-")[:-1]), "gender": r[1] if len(r) > 1 else ""} for r in rows]
            if not found:
                return [*self.extra_voices, *offline]  # no internet now; try again on the next load
            self._voices = found
        return [*self.extra_voices, *offline, *self._voices]

    def state(self) -> dict:
        cfg = voice.load_config()
        return {**{k: cfg[k] for k in ("enabled", "snooze_until", "quiet_hours", "events", "language", "name",
                                       "volume", "rate", "effect", "pronunciations")},
                "voice": self.current_voice(), "quiet_reason": self.why_quiet(), "history": self.history(),
                "hidden": self.hidden, "now": time.time()}


def make_server(panel: Panel, token: str, port: int = 0) -> ThreadingHTTPServer:
    html = (Path(__file__).with_name("panel.html")).read_text(encoding="utf-8")
    nonce = secrets.token_urlsafe(16)
    html = html.replace("__TOKEN__", token).replace("__NONCE__", nonce)
    writing = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code: int, body, kind="application/json"):
            data = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy",
                             f"default-src 'none'; style-src 'nonce-{nonce}'; script-src 'nonce-{nonce}'; "
                             "connect-src 'self'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(data)

        def allowed(self, given: str) -> bool:
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            return host in ("127.0.0.1", "localhost") and hmac.compare_digest(given.encode(), token.encode())

        def do_GET(self):
            path, _, query = self.path.partition("?")
            given = query.removeprefix("k=") if path == "/" else self.headers.get("X-Token") or ""
            if not self.allowed(given):
                return self.reply(403, {"error": "forbidden"})
            self.server.last_seen = time.time()
            if path == "/":
                return self.reply(200, html, "text/html")
            if path == "/api/state":
                return self.reply(200, panel.state())
            if path == "/api/voices":
                return self.reply(200, panel.voices())
            return self.reply(404, {"error": "not found"})

        def do_POST(self):
            if not self.allowed(self.headers.get("X-Token") or ""):
                return self.reply(403, {"error": "forbidden"})
            self.server.last_seen = time.time()
            try:
                size = int(self.headers.get("Content-Length") or 0)
                args = json.loads(self.rfile.read(size))["args"] if 0 < size <= 4096 else None
                if not (isinstance(args, list) and args and all(isinstance(a, str) for a in args)):
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                return self.reply(400, {"error": "bad request"})
            try:
                if args[0] == "try" and len(args) == 2:
                    panel.try_voice(args[1])
                elif args[0] not in ALLOWED:
                    return self.reply(400, {"error": "command not allowed"})
                elif args[0] in ("say", "test", "voice"):  # these speak: must not hold the lock
                    panel.command(args)
                else:
                    with writing:
                        panel.command(args)
            except SystemExit as error:
                return self.reply(422, {"error": str(error).splitlines()[0]})
            except Exception as error:
                return self.reply(500, {"error": repr(error)})
            self.server.last_seen = time.time()
            return self.reply(200, panel.state())

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.last_seen = time.time()
    return server


def run(panel: Panel | None = None, open_browser: bool = True) -> None:
    token = secrets.token_urlsafe(24)
    server = make_server(panel or Panel(), token, int(os.environ.get("VOICE_HERALD_PORT") or 0))

    def watchdog():
        while time.time() - server.last_seen < IDLE_SECONDS:
            time.sleep(5)
        server.shutdown()
    threading.Thread(target=watchdog, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/?k={token}"
    print(f"Voice panel: {url}", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
