# Troubleshooting

Practical fixes for the issues people actually hit wiring a local (stdio) MCP
server into Claude Code / Claude Desktop — tailored to this server (Python,
stdio, `PO_SSID`). Work top to bottom; the first two steps catch most problems.

## The 60-second diagnostic

1. **Run the server's command yourself.** This is the single most useful check.
   In the project root:
   ```powershell
   $env:PO_SSID='42["auth",{...}]'; python -m cmp_server_pocket_option_2026.mcp_server
   ```
   - Prints `Connected to DEMO …` then hangs silently → **it works** (stdio
     servers wait quietly for the client). Ctrl+C to stop.
   - Prints a traceback → that's your real error (missing dep, bad SSID, etc.).
2. **Ask Claude Code to self-check:** run `/doctor` inside a session, or
   `claude doctor` from the shell, and `claude mcp list` to see the server status.

## Common issues

### "failed" status but it actually works
Claude Code captures the server's stderr and can misread a normal startup line
(our `Connected to DEMO`) as an error — a known bug (Claude Code issue #17653).
**Don't trust the status alone; test a tool** ("show my balance"). If the tool
answers, the server is fine.

### No tools appear at all / every server vanished
Almost always **malformed JSON** in the config. One stray comma or brace and
Claude silently loads *nothing* — no error shown. Validate the file:
```powershell
python -c "import json; json.load(open(\"$env:USERPROFILE\.claude.json\")); print('OK')"
```
Fix any error, fully restart Claude, then `/mcp` to reconnect.

### Server "disconnected" / won't start
Run the command manually (step 1). Usual causes here:
- **Missing dependency** in that Python: `pip install "mcp" pydantic "python-socketio[asyncio_client]"`.
- **Wrong interpreter.** The config must point at your **venv** python
  (`...\.venv\Scripts\python.exe`), not a system Python that lacks the packages.
- **Wrong `cwd`.** It must be the project root (the folder that *contains*
  `cmp_server_pocket_option_2026/`), so `-m cmp_server_pocket_option_2026.mcp_server` resolves.

### Auth / "PO_SSID is not set" / connects then errors on a tool
- The `env` block in the config must contain `PO_SSID`, spelled exactly, with
  its inner quotes escaped as `\"` (see `claude_config_example.json`).
- **SSID expired.** These are short-lived. Re-capture a fresh one from the
  browser and update it in the config; restart Claude.
- Setting `PO_SSID` in a terminal does **not** reach Claude — it only reads the
  `env` block in the config file.

### Nothing works / weird corruption mid-session
Something wrote to **stdout**, which is the protocol channel. This server logs
only to stderr, so don't add `print(...)` to stdout anywhere in the code.

### Server name rejected
MCP server names must match `^[a-zA-Z0-9_-]{1,64}$`. `pocketoption` is fine;
avoid spaces or dots in the key.

### Too many servers / slow, truncated context
Keep enabled MCP servers under ~10; each one's tools eat context. Disable ones
you're not using.

### SSL / certificate errors (corporate networks)
A corporate proxy doing TLS inspection, or a wrong system clock, causes
`certificate verify failed`. Fix the clock, update Node.js (fresh root certs),
or add your org's CA. Not applicable on a normal home network.

### Windows note
We launch `python.exe` directly (full path in the config), so the classic
`cmd /c npx` wrapper problem doesn't apply here. If you ever wrap an `npx`-based
server, that one needs `cmd /c`.

## The elephant: region availability

Claude Code and the Anthropic API are **not available in some regions
(e.g. Russia)**. If Claude Code itself can't authenticate with Anthropic, no MCP
config will help — that's upstream of this server and outside its control. This
is separate from the PocketOption connection (the Python side works anywhere;
it's the Claude host that's geo-restricted).

## Still stuck
- `claude --version` — confirm Claude Code is current.
- Re-run the manual command (step 1) and read the traceback.
- Check `status.claude.com` — not every failure is local.
