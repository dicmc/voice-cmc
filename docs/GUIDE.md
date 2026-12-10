# voice-cmc guide

[Português](GUIDE.pt-BR.md) · [Back to the README](../README.md)

- [Install step by step](#install-step-by-step)
- [The settings panel](#the-settings-panel)
- [All commands](#all-commands)
- [Voices and engines](#voices-and-engines)
- [Configuration file](#configuration-file)
- [Privacy and files](#privacy-and-files)
- [How it works](#how-it-works)
- [Troubleshooting](#troubleshooting)
- [Update and uninstall](#update-and-uninstall)
- [FAQ](#faq)

## Install step by step

You need [Claude Code](https://code.claude.com/docs), Python 3.10 or newer, an audio player and `edge-tts`.

### 1. Python, player and voice

**Windows** (PowerShell):

```powershell
winget install Python.Python.3.13
winget install Gyan.FFmpeg
```

Close and reopen the terminal, then:

```powershell
python -m pip install edge-tts
```

**macOS** (the player, `afplay`, is built in):

```bash
brew install python pipx
pipx install edge-tts
pipx ensurepath
```

**Linux** (Debian or Ubuntu):

```bash
sudo apt install python3 pipx ffmpeg
pipx install edge-tts
pipx ensurepath
```

`pipx` is used because recent systems refuse `pip install` outside a virtual environment.

### 2. The plugin

In a terminal:

```bash
claude plugin marketplace add dicmc/voice-cmc
claude plugin install voice-cmc@voice-cmc
```

Inside Claude Code you can use `/plugin marketplace add dicmc/voice-cmc` and
`/plugin install voice-cmc@voice-cmc` instead.

### 3. Check

Fully restart Claude Code, open a **new session** and run:

```
/voice-cmc:voice doctor
/voice-cmc:voice test
```

`doctor` should show no `MISSING` line:

```
python    3.13.1  /usr/bin/python3
edge-tts  ok
offline   none (optional: voice.py offline)
player    ffplay
```

`test` should say "This is how I sound." From now on every session announces itself.

## The settings panel

```
/voice-cmc:voice panel
```

It opens in your browser, in English or Portuguese according to the language of the phrases, and follows
the light or dark theme of your system.

<img src="images/panel-en.png" alt="Settings panel with every control" width="760">

| Area | What it does |
|---|---|
| Switch at the top | Turns all announcements on or off |
| **Voice** | Choose language and voice. **Listen** plays a sample; **Use** keeps it |
| **Style** | Natural, or the deeper butler effect |
| **Sound** | Volume and speed |
| **You** | What the voice calls you, and the language of the phrases |
| **Words that sound wrong** | Write the word and how it should sound |
| **Pause** | Silence for 30 minutes to 4 hours |
| **Quiet hours** | Silence every day between two times |
| **Speak when** | Choose the events: session finished, permission needed |
| **Try a sentence** | Speaks any text now |
| **Last spoken** | The latest announcements; failures appear in red |

When paused, the title changes and **Speak again** appears:

<img src="images/panel-snoozed-en.png" alt="Settings panel while the voice is paused" width="760">

Dark theme:

<img src="images/panel-dark-en.png" alt="Settings panel in the dark theme" width="760">

Changes are saved at once. The page is only reachable from your own computer and closes itself about
five minutes after you close the tab.

## All commands

Type them after `/voice-cmc:voice`, or ask in your own words: "mute the voice for two hours".

| Command | Example | What it does |
|---|---|---|
| `status` | `status` | What is on, which voice, why it is quiet |
| `panel` | `panel` | Opens the settings panel |
| `on`, `off` | `off` | Turns everything on or off; both end a pause |
| `toggle` | `toggle` | Switches on/off and says "Voice on" or "Voice off" |
| `shortcuts` | `shortcuts` | Puts two shortcuts on the desktop: **Voice on-off** and **Voice panel** |
| `snooze` | `snooze 30m`, `snooze 2h`, `snooze end` | Temporary pause |
| `quiet` | `quiet 22:00-08:00`, `quiet off` | Daily quiet hours; may cross midnight |
| `event` | `event stop off` | Chooses events: `stop` (finished) and `permission` |
| `voices` | `voices en-GB` | Lists online voices |
| `voice` | `voice en-GB-RyanNeural` | Plays a sample and switches; keeps the old voice if it fails |
| `offline` | `offline` | Downloads (about 60 MB) and uses an offline voice |
| `engine` | `engine system` | `edge`, `piper`, `system` or `command` |
| `effect` | `effect butler` | Deeper voice; `effect none` undoes it |
| `volume` | `volume 60` | 0 to 100 |
| `rate` | `rate 10` | Speed, -50 to 100 percent |
| `language` | `language pt` | Language of the phrases: `en` or `pt` |
| `name` | `name Ana`, `name off` | What the voice calls you |
| `pronounce` | `pronounce nginx = engine x` | Fixes a word; `pronounce nginx =` removes it |
| `say` | `say Lunch time` | Speaks a text now |
| `test` | `test` | Speaks the sample phrase |
| `log` | `log` | The last 15 announcements |
| `doctor` | `doctor` | Finds what is missing |

## Voices and engines

| Engine | Quality | Internet | Install |
|---|---|---|---|
| `edge` (default) | Natural | Yes | `edge-tts` |
| `piper` | Good | No | `piper-tts` and a voice of about 60 MB |
| `system` | Basic | No | Nothing on Windows and macOS; `espeak-ng` on Linux |
| `command` | Yours | Depends | Your own program |

### Online voice

`voices` lists those available. Examples: `en-US-AndrewNeural` (default), `en-GB-RyanNeural`,
`pt-BR-AntonioNeural`. Changing `language` changes the phrases, not the voice: choose a matching one.

### Offline voice

```bash
python -m pip install piper-tts
```

Then run `/voice-cmc:voice offline`. It picks a voice for your language; to pick another, pass
its name from the [samples page](https://rhasspy.github.io/piper-samples): `offline en_US-ryan-medium`.
Once installed, it also takes over when the online voice fails, if it speaks the language of your phrases.

`piper-tts` must be in the same Python that runs the plugin (the first line of `doctor`).
[Piper](https://github.com/OHF-Voice/piper1-gpl) is a separate GPL program and each voice has its own license.

### Your own program

Any program that turns text into a WAV file can be the voice. Edit `config.json`:

```json
{
  "engine": "command",
  "voice": "my-voice",
  "command": ["my-tts", "--voice", "{voice}", "--text", "{text}", "--out", "{out}"],
  "health_url": "http://127.0.0.1:3900/health",
  "fallback_voice": "en-US-GuyNeural"
}
```

- `{text}`, `{voice}` and `{out}` must each be a whole item of the list.
- The program has 180 seconds to write the file and must exit with code 0.
- `health_url` is optional: if it does not answer, the program is skipped and `fallback_voice` speaks.
- Speed and effect are up to your program.

Only clone a voice with permission from the person it belongs to.

## Configuration file

`~/.claude/voice-cmc/config.json` (on Windows, `%USERPROFILE%\.claude\voice-cmc\config.json`).
It appears the first time you change something.

| Key | Default | Values |
|---|---|---|
| `enabled` | `true` | `true`, `false` |
| `snooze_until` | `0` | End of the pause, as a Unix time |
| `quiet_hours` | `""` | `"22:00-08:00"` |
| `events` | `{"stop": true, "permission": true}` | Which events speak |
| `language` | `"en"` | `"en"`, `"pt"` |
| `name` | `""` | Your name |
| `engine` | `"edge"` | `"edge"`, `"piper"`, `"system"`, `"command"` |
| `voice` | `"en-US-AndrewNeural"` | Voice id |
| `volume` | `100` | 0 to 100 |
| `rate` | `0` | -50 to 100 |
| `effect` | `"none"` | `"none"`, `"butler"` |
| `pronunciations` | `{}` | `{"nginx": "engine x"}` |
| `command` | `[]` | Program of the `command` engine |
| `health_url` | `""` | Address checked before running it |
| `fallback_voice` | `""` | Online voice used if it fails |

Environment variables:

| Variable | Effect |
|---|---|
| `VOICE_CMC_HOME` | Another folder for settings, cache and log |
| `CLAUDE_CONFIG_DIR` | Used instead of `~/.claude` when set |
| `VOICE_CMC_PORT` | Fixed port for the panel |

## Privacy and files

- **`edge` engine:** the spoken sentence, including the **session title** and your name, is sent to
  Microsoft's speech service.
- **`piper` and `system` engines:** the sentence stays on your machine.
- **`command` engine:** depends on your program, and `fallback_voice` is online.
- No telemetry. The session transcript is read locally, only to find the title.

These files stay in the settings folder:

| File | Content |
|---|---|
| `config.json` | Your settings |
| `voice.log` | Last 500 sentences spoken |
| `cache/` | Last 200 audio files |
| `models/` | Offline voices |
| `speaking.lock` | Exists only while speaking |

## How it works

```mermaid
flowchart LR
  A[Session finishes or asks permission] --> B[Claude Code hook]
  B --> C{On, not paused, outside quiet hours?}
  C -- no --> D[Stays quiet]
  C -- yes --> E[Background process]
  E --> F[Waits for its turn to speak]
  F --> G[Creates or reuses the audio]
  G --> H[Plays it]
```

The hook returns at once, so Claude never waits for the voice. A lock file lets only one session speak
at a time. The idle reminder is ignored, as it would only repeat "ready". The title is the one shown in
the app; without one, the folder name is spoken.

## Troubleshooting

Start with `/voice-cmc:voice doctor`, then `status`, then `log`.

| Symptom | Cause and fix |
|---|---|
| Command not found | Plugin not loaded: run `claude plugin list`, then restart Claude Code |
| `test` speaks, sessions do not | Open a new session; check `status` for a pause, quiet hours or an event turned off |
| `edge-tts MISSING` | Run the command that `doctor` prints, or use `pipx install edge-tts` |
| `externally-managed-environment` | Your system blocks `pip`: use `pipx install edge-tts` |
| `player MISSING` | Install FFmpeg and restart the terminal and Claude Code |
| "Python was not found" on Windows | Install Python and turn off its Microsoft Store alias in "App execution aliases" |
| "could not create the audio" | No internet, or wrong voice id: try `voices`, or install the offline voice |
| Speaks twice | Another notification hook in `settings.json`: remove one |
| Speaks the folder name | The session has no title yet |
| Accent from another language | Choose a voice of the same language as the phrases |
| Wrong word | Use `pronounce` |
| Panel does not open | Copy the `http://127.0.0.1:...` address it prints |
| Panel stopped responding | It closed after being idle: run `panel` again |

Still stuck? Open an issue with the output of `doctor` and `status`, without private data.

## Update and uninstall

Update:

```bash
claude plugin marketplace update voice-cmc
claude plugin update voice-cmc@voice-cmc
```

Uninstall:

```bash
claude plugin uninstall voice-cmc@voice-cmc
claude plugin marketplace remove voice-cmc
```

Settings, log and audio remain in `~/.claude/voice-cmc`; delete that folder to remove everything.

## FAQ

**Does it cost anything?** No. The announcements use no Claude tokens. Only commands typed in the chat
do, since Claude runs them.

**Does it work in the desktop app?** Yes, in local sessions. A cloud session runs on another computer, so it is not heard.

**Are the phrases recorded?** No, each is generated. A repeated sentence reuses its audio.

**Can it speak another language?** Phrases come in English and Portuguese. To add one, see
[CONTRIBUTING](../CONTRIBUTING.md).

**Was it tested on my system?** It is used daily on Windows 11. macOS and Linux have code for them but
have not been tried on real machines yet: reports are welcome.
