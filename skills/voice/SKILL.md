---
name: voice
description: Control the spoken session announcements of voice-cmc. Use when the user wants to turn the voice on or off, mute or snooze it, set quiet hours, change or list voices, adjust volume or speed, fix a pronunciation, test the voice, or find out why it is silent.
argument-hint: "[on | off | snooze 1h | voice <id> | volume 70 | status]"
---

# Voice control

Run the control script with the command that matches the request, then report the result in one line,
in the user's language.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/voice.py" <command>
```

If `python` is not found, use `python3`. Put every value in quotes. Request: $ARGUMENTS
(empty: run `status`).

| The user wants | Command |
|---|---|
| A screen, menu or panel to change things | `panel` (run in the background; it opens the browser) |
| Current state | `status` |
| Turn on / turn off | `on` / `off` |
| Switch without saying which / desktop shortcut, button, one click outside Claude | `toggle` / `shortcuts` |
| Quiet for a while / end it | `snooze "2h"` / `snooze end` |
| Quiet every night / cancel | `quiet "22:00-08:00"` / `quiet off` |
| Only some events | `event stop off`, `event permission on` |
| See voices / switch voice | `voices "pt-BR"` / `voice "pt-BR-AntonioNeural"` |
| Deeper, butler-like / natural again | `effect butler` / `effect none` |
| Louder, softer | `volume 70` (0 to 100) |
| Faster, slower | `rate 10` (-50 to 100, percent) |
| Language of the phrases | `language en` or `language pt` |
| What the voice calls them | `name "Ana"` / `name off` |
| A word sounds wrong | `pronounce "nginx = engine x"` |
| A voice that needs no internet | `offline` (downloads about 60 MB: ask first) |
| Hear it | `test` or `say "text"` |
| It is silent or failing | `doctor`, then `log` |

- Switching voice without a name: run `voices`, offer three, let the user choose. `voice` speaks a
  sample first and keeps the old voice if the new one fails.
- Changing the language: also pick a voice of that language.
- Never install a package or download a voice without asking. `doctor` prints the exact command to suggest.
