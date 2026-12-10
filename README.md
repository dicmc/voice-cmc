# voice-cmc

[Português](README.pt-BR.md)

A Claude Code plugin that says, out loud, which session finished and which one needs your permission.
Made for people who run several sessions at once and miss the notifications.

> "Ana, checkout page is ready."

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-dark-en.png">
  <img src="docs/images/panel-en.png" alt="Settings panel: voice, volume, pause and quiet hours" width="760">
</picture>

## Features

- **Says which session** finished or needs your permission, by its title.
- **One voice at a time**, even with many sessions open, and Claude never waits for it.
- **Full control:** on and off, pause, daily quiet hours, volume, speed, pronunciation.
- **Settings panel** in the browser, or plain requests to Claude.
- **Hundreds of free natural voices**, or one that works without internet.
- **English and Portuguese.** No telemetry, no Claude tokens spent on announcements.

## Documentation

**[Complete guide](docs/GUIDE.md):** [install step by step](docs/GUIDE.md#install-step-by-step) ·
[panel](docs/GUIDE.md#the-settings-panel) · [commands](docs/GUIDE.md#all-commands) ·
[voices](docs/GUIDE.md#voices-and-engines) · [configuration](docs/GUIDE.md#configuration-file) ·
[privacy](docs/GUIDE.md#privacy-and-files) · [troubleshooting](docs/GUIDE.md#troubleshooting) ·
[update and uninstall](docs/GUIDE.md#update-and-uninstall) · [FAQ](docs/GUIDE.md#faq)

Used daily on Windows 11; macOS and Linux still need testing on real machines.

## Install

Requirements: Claude Code, Python 3.10 or newer, and an audio player (`ffplay` from
[FFmpeg](https://ffmpeg.org/download.html) or `mpv`; macOS already has one).

```bash
python -m pip install edge-tts
```

Then, inside Claude Code:

```
/plugin marketplace add dicmc/voice-cmc
/plugin install voice-cmc@voice-cmc
```

Start a new session and try `/voice-cmc:voice test`.

## Control the voice

Run `/voice-cmc:voice panel` to open a settings page in your browser, use the commands below, or just ask Claude ("mute the voice for two hours").

| Command | What it does |
|---|---|
| `/voice-cmc:voice status` | Shows what is on and why it is quiet |
| `/voice-cmc:voice off` / `on` | Turns everything off or on |
| `/voice-cmc:voice shortcuts` | Desktop shortcuts to switch the voice on/off and open the panel with one click, without opening Claude |
| `/voice-cmc:voice snooze 2h` | Stays quiet for a while (`snooze end` to stop) |
| `/voice-cmc:voice quiet 22:00-08:00` | Quiet hours every day (`quiet off`) |
| `/voice-cmc:voice event stop off` | Only speaks for permission requests |
| `/voice-cmc:voice voices en-GB` | Lists voices |
| `/voice-cmc:voice voice en-GB-RyanNeural` | Switches voice, after playing a sample |
| `/voice-cmc:voice offline` | Downloads and uses a voice that needs no internet |
| `/voice-cmc:voice effect butler` | Deeper, butler-like voice (`effect none` to undo) |
| `/voice-cmc:voice volume 60` | Volume, 0 to 100 |
| `/voice-cmc:voice rate 10` | Speed, -50 to 100 percent |
| `/voice-cmc:voice language pt` | Language of the phrases: `en` or `pt` |
| `/voice-cmc:voice name Ana` | What the voice calls you |
| `/voice-cmc:voice pronounce nginx = engine x` | Fixes how a word sounds |
| `/voice-cmc:voice doctor` | Finds what is missing |

Settings live in `~/.claude/voice-cmc/config.json`.

## Voice engines

| Engine | Quality | Needs internet | Notes |
|---|---|---|---|
| `edge` (default) | Natural | Yes | Free, through [edge-tts](https://github.com/rany2/edge-tts) |
| `piper` | Good | No | Runs on your machine; `/voice-cmc:voice offline` downloads a 60 MB voice |
| `system` | Basic | No | Windows, macOS `say`, or `espeak-ng` on Linux |
| `command` | Yours | Depends | Any program that turns text into a WAV file |

The offline voice is optional and is not stored in this repository:

```bash
python -m pip install piper-tts
```

Then run `/voice-cmc:voice offline`. Once installed, it also takes over whenever the internet
fails. [Piper](https://github.com/OHF-Voice/piper1-gpl) is a separate program under the GPL, and
each [voice](https://rhasspy.github.io/piper-samples) has its own license.

To use your own text-to-speech program, edit `config.json`:

```json
{
  "engine": "command",
  "voice": "my-voice",
  "command": ["my-tts", "--voice", "{voice}", "--text", "{text}", "--out", "{out}"],
  "health_url": "http://127.0.0.1:3900/health",
  "fallback_voice": "en-US-GuyNeural"
}
```

`health_url` is optional: when it does not answer, the fallback voice speaks instead.
Only clone a voice when you have permission from the person it belongs to.

## Privacy

With the `edge` engine, the spoken sentence, which includes the **session title**, is sent to
Microsoft's speech service. Use `offline` or `engine system` to keep everything on your machine. The plugin reads
the local session transcript only to find its title, and sends no telemetry.

## How it works

Two Claude Code hooks, `Stop` and `Notification`, call `scripts/voice.py hook`. It checks your
settings, starts the speech in the background and returns at once, so Claude never waits. A lock file
keeps two sessions from talking over each other.

## Troubleshooting

- **Silent:** run `doctor`, then `status` (it may be snoozed or in quiet hours).
- **Speaks twice:** you have another notification hook in `settings.json`; remove one.
- **Wrong word:** use `pronounce`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).
