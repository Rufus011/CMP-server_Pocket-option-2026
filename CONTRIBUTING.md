# Contributing

Thanks for wanting to help — issues, ideas, and pull requests are all welcome. 🟢

## Reporting bugs / suggesting features

- Use the **issue templates** (Bug report / Feature request) — they pop up when you
  click *New issue*.
- For bugs, include your **OS**, **Python version** (must be 3.13 — see
  `.python-version`), and which host/model you used (Claude / GPT / Grok).
- **⚠️ Redact your SSID and any account token** before pasting logs or a `dump.jsonl`.
  Your SSID = full access to your trading account.

## Development setup

```bash
# use Python 3.13 (the project is pinned to it — see .python-version)
python -m venv .venv
# Windows: .\.venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

Before opening a PR, make sure all three pass:

```bash
pytest                               # 66 offline tests — no network, no SSID
ruff check .                         # lint
mypy cmp_server_pocket_option_2026   # types
```

## House rules

A few invariants keep this project safe and consistent (they're also in `CLAUDE.md`):

- **Demo stays the default.** Real-money trading only turns on via
  `allow_real=True` / `PO_ALLOW_REAL=1`. Never flip that default.
- **Don't change the Python version** or narrow `requires-python` without discussion.
- **`mcp_server.py` logs to stderr only** — the stdio transport needs a clean stdout.
  No `print()` there.
- **Touching the parser?** The positional indices in `models.py` are covered by
  offline fixtures in `tests/`. Update the tests in the same PR.
- **Never commit secrets** — `sessions/`, `.env`, and `dump.jsonl` are git-ignored
  for a reason.

## Good first contributions

- New technical indicators the model can request.
- More model adapters (a new `run_*.py` for another provider).
- Smarter multi-agent desk coordination on the opinion board.
- Docs, examples, and translations.

By contributing you agree your work is released under the project's [MIT License](LICENSE).
