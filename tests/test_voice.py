import io
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import voice  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICE_CMC_HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def spawned(monkeypatch):
    calls = []
    monkeypatch.setattr(voice.subprocess, "Popen", lambda cmd, **kw: calls.append(cmd))
    return calls


def hook(**data):
    voice.run_hook(json.dumps(data))


def test_finished_session_is_announced(spawned):
    hook(hook_event_name="Stop", cwd="/work/shop")
    assert spawned[0][-2:] == ["stop", "shop"]


def test_permission_is_announced_but_idle_reminder_is_not(spawned):
    hook(hook_event_name="Notification", notification_type="idle_prompt", message="waiting", cwd="/a")
    assert spawned == []
    hook(hook_event_name="Notification", notification_type="permission_prompt", cwd="/a")
    hook(hook_event_name="Notification", message="Claude needs your permission to use Bash", cwd="/a")
    assert [c[-2] for c in spawned] == ["permission", "permission"]


@pytest.mark.parametrize("text", ["", "not json", "[]", "null", "{}"])
def test_bad_hook_input_is_ignored(spawned, text):
    voice.run_hook(text)
    assert spawned == []


def test_off_and_on(spawned):
    voice.cli(["off"])
    hook(hook_event_name="Stop", cwd="/a")
    assert spawned == []
    voice.cli(["on"])
    hook(hook_event_name="Stop", cwd="/a")
    assert len(spawned) == 1


def test_snooze_silences_then_ends(spawned):
    voice.cli(["snooze", "2h"])
    assert 7100 < voice.load_config()["snooze_until"] - time.time() <= 7200
    hook(hook_event_name="Stop", cwd="/a")
    assert spawned == []
    voice.cli(["snooze", "end"])
    assert voice.silent_reason(voice.load_config()) == ""


def test_one_event_can_be_off(spawned):
    voice.cli(["event", "stop", "off"])
    hook(hook_event_name="Stop", cwd="/a")
    hook(hook_event_name="Notification", notification_type="permission_prompt", cwd="/a")
    assert [c[-2] for c in spawned] == ["permission"]


@pytest.mark.parametrize("hour,quiet", [(23, True), (3, True), (8, False), (12, False), (22, True)])
def test_quiet_hours_cross_midnight(hour, quiet):
    assert voice.in_quiet_hours("22:00-08:00", datetime(2026, 1, 1, hour)) is quiet


def test_voice_that_cannot_speak_is_not_saved(monkeypatch):
    before = voice.load_config()["voice"]
    monkeypatch.setattr(voice, "play", lambda cfg, text: (False, "nope"))
    with pytest.raises(SystemExit):
        voice.cli(["voice", "xx-XX-NobodyNeural"])
    assert voice.load_config()["voice"] == before


def test_switch_voice(monkeypatch):
    monkeypatch.setattr(voice, "play", lambda cfg, text: (True, ""))
    voice.cli(["engine", "system"])
    voice.cli(["voice", "pt-BR-AntonioNeural"])
    cfg = voice.load_config()
    assert (cfg["voice"], cfg["engine"]) == ("pt-BR-AntonioNeural", "edge")


@pytest.mark.parametrize("args", [["volume", "101"], ["volume", "loud"], ["rate", "-51"], ["snooze", "soon"],
                                  ["quiet", "25:00-08:00"], ["quiet", "x"], ["event", "stop"], ["volume"],
                                  ["language", "xx"], ["engine", "magic"], ["effect", "robot"], ["nonsense"]])
def test_bad_values_are_refused_and_change_nothing(args):
    with pytest.raises(SystemExit):
        voice.cli(args)
    assert voice.load_config() == voice.DEFAULTS


def test_broken_config_falls_back_to_defaults(isolated_home):
    (isolated_home / "config.json").write_text("{oops", encoding="utf-8")
    assert voice.load_config() == voice.DEFAULTS


def test_title_comes_from_the_transcript(tmp_path):
    file = tmp_path / "t.jsonl"
    file.write_text('{"type":"custom-title","customTitle":"Old"}\n{broken "custom-title"\n'
                    '{"type":"custom-title","customTitle":"New"}\n', encoding="utf-8")
    assert voice.session_title(str(file), "/x") == "New"


def test_worktree_name_is_readable():
    assert voice.session_title("", r"C:\repo\.claude\worktrees\fix-login-c4aa5b") == "fix login"


def test_text_is_speakable():
    assert voice.clean("CLIENT - **Shop** (fork) 🚀") == "CLIENT, Shop"
    assert voice.clean("deploy nginx now", {"nginx": "engine x"}) == "deploy engine x now"


def test_phrase_uses_name_and_language():
    cfg = {**voice.DEFAULTS, "name": "Ana", "language": "pt"}
    assert voice.phrase(cfg, "stop", "Loja") == "Ana, a sessão Loja ficou pronta."


def test_unavailable_command_engine_uses_the_fallback_voice(monkeypatch):
    cfg = {**voice.DEFAULTS, "engine": "command", "command": ["app", "{text}"], "voice": "x",
           "health_url": "http://127.0.0.1:9/", "fallback_voice": "en-US-GuyNeural"}
    ran = []

    def run(cmd, timeout):
        ran.append(cmd)
        Path(cmd[-1]).write_bytes(b"x" * 1000)
        return True
    monkeypatch.setattr(voice, "_run", run)
    assert voice.synthesize(cfg, "hello").suffix == ".mp3"
    assert "app" not in ran[0] and "en-US-GuyNeural" in ran[0]


def test_failed_audio_is_never_cached(monkeypatch, isolated_home):
    def run(cmd, timeout):
        Path(cmd[-1]).write_bytes(b"half")
        return False
    monkeypatch.setattr(voice, "_run", run)
    assert voice.synthesize(dict(voice.DEFAULTS), "hello") is None
    assert list((isolated_home / "cache").iterdir()) == []


def test_lock_is_released_after_an_error(monkeypatch, isolated_home):
    def boom(cfg, text):
        raise RuntimeError
    monkeypatch.setattr(voice, "play", boom)
    with pytest.raises(RuntimeError):
        voice.speak(dict(voice.DEFAULTS), "x")
    assert not (isolated_home / voice.LOCK_NAME).exists()


def test_hook_never_fails(monkeypatch):
    monkeypatch.setattr(voice, "run_hook", lambda _: 1 / 0)
    monkeypatch.setattr(sys, "argv", ["voice.py", "hook"])
    monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
    voice.main()


def test_command_line_help_lists_every_command():
    for name in ("on", "off", "snooze", "quiet", "voice", "voices", "volume", "rate", "doctor"):
        assert name in voice.cli(["help"])


def test_hook_prefers_the_same_python_the_docs_install_into():
    # On Windows `python3` can be a second install without edge-tts: the hook ran there and stayed silent.
    root = Path(__file__).resolve().parents[1]
    hooks = json.loads((root / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    for groups in hooks.values():
        assert groups[0]["hooks"][0]["command"].startswith("python ")


def test_edge_tts_from_another_python_is_found(monkeypatch):
    monkeypatch.setattr(voice.importlib.util, "find_spec", lambda name: None)
    monkeypatch.setattr(voice.shutil, "which", lambda name: "/bin/edge-tts" if name == "edge-tts" else None)
    assert voice.edge_command() == ["/bin/edge-tts"]


# ------------------------------------------------------------ panel

@pytest.fixture
def panel_server():
    import threading

    import panel
    server = panel.make_server(panel.Panel(), "secret")
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def call(path, body=None, token="secret", host=None):
        import http.client
        con = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        headers = {"X-Token": token, **({"Host": host} if host else {})}
        con.request("POST" if body is not None else "GET", path, body, headers)
        answer = con.getresponse()
        return answer.status, answer.read().decode("utf-8")
    yield call
    server.shutdown()
    server.server_close()


def test_panel_needs_the_token_and_a_local_host(panel_server):
    body = json.dumps({"args": ["off"]})
    assert panel_server("/?k=wrong")[0] == 403
    assert panel_server("/api/state", token="wrong")[0] == 403
    assert panel_server("/api/cmd", body, token="")[0] == 403
    assert panel_server("/api/cmd", body, host="evil.example")[0] == 403
    assert voice.load_config()["enabled"] is True
    assert panel_server("/?k=secret")[0] == 200


def test_panel_changes_settings(panel_server):
    status, text = panel_server("/api/cmd", json.dumps({"args": ["volume", "40"]}))
    assert status == 200 and json.loads(text)["volume"] == 40
    assert voice.load_config()["volume"] == 40


def test_panel_reports_bad_values(panel_server):
    assert panel_server("/api/cmd", json.dumps({"args": ["volume", "400"]}))[0] == 422
    for bad in ("", "x", "[]", '{"args": []}', '{"args": [1]}'):
        assert panel_server("/api/cmd", bad)[0] == 400


def test_panel_cannot_choose_which_program_runs(panel_server):
    for verb in ("engine", "doctor", "command", "_say"):
        assert panel_server("/api/cmd", json.dumps({"args": [verb, "command"]}))[0] == 400
    assert "command" not in json.loads(panel_server("/api/state")[1])


# ------------------------------------------------------------ offline voice

def install_model(home, name="en_US-ljspeech-medium"):
    (home / "models").mkdir(exist_ok=True)
    (home / "models" / f"{name}.onnx").write_bytes(b"x")
    (home / "models" / f"{name}.onnx.json").write_text("{}")


def test_offline_voice_takes_over_when_the_internet_fails(monkeypatch, isolated_home):
    install_model(isolated_home)
    ran = []

    def run(cmd, timeout):
        ran.append(cmd)
        if "piper" not in cmd:
            return False
        Path(cmd[cmd.index("-f") + 1]).write_bytes(b"x" * 1000)
        return True
    monkeypatch.setattr(voice, "_run", run)
    assert voice.synthesize(dict(voice.DEFAULTS), "hello").suffix == ".wav"
    assert len(ran) == 2


def test_sample_never_uses_another_voice(monkeypatch, isolated_home):
    install_model(isolated_home)
    ran = []
    monkeypatch.setattr(voice, "_run", lambda cmd, timeout: ran.append(cmd) and False)
    with pytest.raises(SystemExit):
        voice.cli(["voice", "en-US-GuyNeural"])
    assert len(ran) == 1 and "piper" not in ran[0]


def test_choosing_an_installed_model_uses_piper(monkeypatch, isolated_home):
    install_model(isolated_home)
    monkeypatch.setattr(voice, "play", lambda cfg, text: (True, ""))
    voice.cli(["voice", "en_US-ljspeech-medium"])
    assert voice.load_config()["engine"] == "piper"
    assert "strict" not in json.loads((isolated_home / "config.json").read_text(encoding="utf-8"))


def test_offline_refuses_odd_names_and_drops_half_downloads(monkeypatch, isolated_home):
    with pytest.raises(SystemExit):
        voice.cli(["offline", "../evil"])
    monkeypatch.setattr(voice.importlib.util, "find_spec", lambda name: True)

    def run(cmd, timeout):
        (isolated_home / "models" / "en_US-ljspeech-medium.onnx").write_bytes(b"half")
        return False
    monkeypatch.setattr(voice, "_run", run)
    with pytest.raises(SystemExit):
        voice.cli(["offline"])
    assert voice.installed_models() == [] and not list((isolated_home / "models").iterdir())


def test_effect_shapes_the_voice_but_not_your_own_program(monkeypatch, tmp_path):
    monkeypatch.setattr(voice.shutil, "which", lambda name: name)
    monkeypatch.setattr(voice, "synthesize", lambda cfg, text: tmp_path / "a.wav")
    ran = []
    monkeypatch.setattr(voice, "_run", lambda cmd, timeout: ran.append(cmd) or True)
    voice.play({**voice.DEFAULTS, "effect": "butler"}, "x")
    voice.play({**voice.DEFAULTS, "effect": "butler", "engine": "command"}, "x")
    assert "-af" in ran[0] and "-af" not in ran[1]


def test_panel_declares_both_color_schemes():
    # without it the browser draws a black clock icon on the dark page
    html = (Path(__file__).parent.parent / "scripts" / "panel.html").read_text(encoding="utf-8")
    assert "color-scheme:light dark" in html


def test_documentation_links_point_to_real_files_and_sections():
    import re
    root = Path(__file__).parent.parent
    slug = lambda t: re.sub(r"[^\w\- ]", "", t.lower()).strip().replace(" ", "-")
    broken = []
    for doc in [*root.glob("*.md"), *root.glob("docs/*.md")]:
        text = re.sub(r"```.*?```", "", doc.read_text(encoding="utf-8"), flags=re.S)
        for link in re.findall(r'\]\(([^)\s]+)\)|(?:src|srcset)="([^"]+)"', text):
            link = link[0] or link[1]
            if "://" in link:
                continue
            path, _, anchor = link.partition("#")
            target = (doc.parent / path) if path else doc
            if not target.exists():
                broken.append(f"{doc.name}: {link}")
            elif anchor:
                heads = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), flags=re.M)
                if anchor not in [slug(h) for h in heads]:
                    broken.append(f"{doc.name}: {link}")
    assert not broken


def test_toggle_flips_and_speaks(monkeypatch):
    spoken = []
    monkeypatch.setattr(voice, "speak", lambda cfg, text: spoken.append(text) or (True, ""))
    voice.cli(["snooze", "2h"])
    assert voice.cli(["toggle"]) == "Voice off."
    cfg = voice.load_config()
    assert cfg["enabled"] is False and cfg["snooze_until"] == 0
    assert voice.cli(["toggle"]) == "Voice on." and voice.load_config()["enabled"] is True
    assert spoken == ["Voice off.", "Voice on."]


def test_shortcuts_point_to_toggle_and_panel(tmp_path, monkeypatch):
    if sys.platform == "win32":
        runs = []
        monkeypatch.setattr(voice.subprocess, "run", lambda cmd, **kw: runs.append(kw["env"]["VC_ARGS"]))
        made = voice.make_shortcuts(tmp_path)
        assert [m.name for m in made] == ["Voice on-off.lnk", "Voice panel.lnk"]
        assert runs[0].endswith(" toggle") and runs[1].endswith(" panel")
    else:
        made = voice.make_shortcuts(tmp_path)
        assert "toggle" in made[0].read_text() and "panel" in made[1].read_text()
