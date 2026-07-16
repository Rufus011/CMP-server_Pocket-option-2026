# SETUP — connect any model to your PocketOption trading tools

This project has **one core** (`cmp_server_pocket_option_2026/`) exposed through **one MCP
server** (`mcp_server.py`). Every model connects to that same server — either by
**config file** (Claude, Cursor, …) or by a **runner script** (GPT, Grok, any
OpenAI-compatible LLM). Pick your row:

| You want to use… | How it connects | What you use |
|---|---|---|
| **Claude Code / Claude Desktop** | config file | `.claude.json` / `claude_config_example.json` |
| **Cursor** (or Windsurf / VS Code) | config file | `cursor_mcp_example.json` |
| **GPT (OpenAI)** | runner script | `python run_gpt.py` |
| **Grok (xAI)** | runner script | `python run_grok.py` |
| **Any other LLM** (DeepSeek, OpenRouter, local/Ollama, …) | runner script | `python run_any.py` |
| **+ TradingView data** (non-OTC pairs) | second MCP server, alongside | see §TradingView |

---

## One-time install

From the project root (with your virtualenv active):

```powershell
python -m pip install "mcp" pydantic "python-socketio[asyncio_client]"
# only if you'll use a runner script (GPT / Grok / any):
python -m pip install openai-agents
```

## One-time: get your SSID

1. Log in at pocketoption.com, switch to the **Demo** account.
2. F12 → **Network** → filter `websocket` → click the `socket.io` connection →
   **Messages** → copy the frame starting with `42["auth",{...}]` that contains
   `session`, `isDemo`, `platform` (NOT the `sessionToken` one).

SSIDs expire — grab a fresh one if you hit an auth error.

---

## Config-file hosts (Claude, Cursor, …)

The block is the same everywhere; only the file location differs.

- **Claude Desktop:** `%APPDATA%\Claude\claude_desktop_config.json` (Win) /
  `~/Library/Application Support/Claude/claude_desktop_config.json` (mac)
- **Claude Code:** `~/.claude.json`
- **Cursor:** `~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (per project)

Copy the `mcpServers` block from `claude_config_example.json` (or
`cursor_mcp_example.json`), set the paths to your project and your venv python,
paste your DEMO SSID, and restart the app. Ask it: *"What PocketOption tools do
you have?"*

## Runner scripts (GPT, Grok, any LLM)

Each is a tiny file with instructions at the top. Set the keys + `PO_SSID`, run it,
then chat.

```powershell
# GPT
$env:OPENAI_API_KEY='sk-...'; $env:PO_SSID='42["auth",{...}]'; python run_gpt.py

# Grok
$env:XAI_API_KEY='xai-...'; $env:PO_SSID='42["auth",{...}]'; python run_grok.py

# Any OpenAI-compatible model (example: DeepSeek)
$env:LLM_BASE_URL='https://api.deepseek.com/v1'; $env:LLM_API_KEY='sk-...'; $env:LLM_MODEL='deepseek-chat'; $env:PO_SSID='42["auth",{...}]'; python run_any.py
```

(The model must support tool/function calling.)

---

## TradingView (optional extra data for NON-OTC pairs)

OTC pairs are synthetic — outside data can't help, so the model analyses them from
candles. For **real** pairs you can add a **separate** TradingView MCP server
([`atilaahmettaner/tradingview-mcp`](https://github.com/atilaahmettaner/tradingview-mcp),
needs [`uv`](https://astral.sh/uv), **no** account). The model then sees both
tool sets and combines them. Nothing in this project changes.

- **Config hosts (Claude/Cursor):** keep the `tradingview` block that's already in
  the example config (remove it to disable).
- **Runner scripts (GPT/Grok/any):** set `ENABLE_TRADINGVIEW=1` before running,
  e.g. `$env:ENABLE_TRADINGVIEW='1'; python run_gpt.py`. If `uv` isn't installed
  the runner just skips it and continues.

---

## Safety & honest notes

- **Demo by default.** Real-money orders are refused unless the server is started
  with `PO_ALLOW_REAL=1`. Don't set that until you fully trust your setup.
- **Keep your SSID private** — it's full access to your account. It lives only in
  the config's `env` block / your shell, never in the code.
- **Region:** Claude Code / the Anthropic API aren't available in some regions
  (e.g. Russia). GPT/Grok/other providers may be, so the runner scripts can be a
  path there — subject to each provider's own availability.
- **Reality check:** binary options are negative-expectation by design, and OTC
  prices are broker-controlled. No model creates an edge that isn't there. Treat
  this as an automation / learning project; test on demo.

Stuck? See `TROUBLESHOOTING.md`.
