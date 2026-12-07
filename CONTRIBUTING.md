# Contributing

```bash
python -m pip install pytest
python -m pytest
claude plugin validate .
```

- Runtime code uses the standard library only.
- The hook must return fast and must never fail: a notifier cannot get in Claude's way.
- A bug fix comes with a test that fails without it.
- New language: add an entry to `PHRASES` in `scripts/voice.py`.

Try your local copy with `claude --plugin-dir .`
