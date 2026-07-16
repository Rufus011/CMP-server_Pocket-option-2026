# Changelog

## Renamed to "CMP-server_Pocket option 2026"

The whole library was renamed. Machine-readable identifiers use normalized forms
of that name (Python can't have spaces/hyphens/caps in an import path):

- Import package: `cmp_server_pocket_option_2026` (was `pocket_option_v4`)
- Install / PyPI name: `cmp-server-pocket-option-2026`
- Project folder: `CMP-server_Pocket-option-2026`

**Breaking:** update your MCP config to launch the new module —
`python -m cmp_server_pocket_option_2026.mcp_server` (the old
`-m pocket_option_v4.mcp_server` no longer resolves). The example configs are
already updated. The broker-facing names (`PocketOption`, `PO_SSID`, and the
`pocketoption-mcp` / `pocketoption-login` commands) are unchanged.


## 0.1.0 — hardening & packaging pass

### Fixed
- **Minimum Python raised to 3.10 (CI caught this).** `requires-python` claimed `>=3.9`,
  but the `mcp` dependency itself requires >=3.10 — so a 3.9 install could never resolve
  (`No matching distribution found for mcp<2,>=1.28`). Updated `requires-python`, the
  trove classifiers, ruff's `target-version` (py310), the CI matrix (3.10–3.13) and the
  docs to match reality.

- **client.py:** `result()` referenced `OrderError` without importing it — a
  timeout on an unknown deal raised `NameError` instead of a clear error. Imported.
- **models.py:** `Asset.expirations` could contain duplicate durations; now
  de-duplicated (and still sorted), so `expiration in asset.expirations` is exact.

### Changed (efficiency / robustness)
- **Manual: mandatory full-toolkit use + all three trade horizons.** Added a strict
  section requiring models to use every analysis tool (not trade off a single glance) and
  to actively scan and be ready to trade short- (~5s–3min), medium- (~5–30min) and
  long-term (~1h+) horizons each session — while explicitly clarifying that mandatory
  *coverage* never means forcing a trade with no setup (that's overtrading).
- **GPT default model updated + model-selection docs.** `run_gpt.py` defaulted to
  `gpt-4.1` (a prior generation); changed the default to the current `gpt-5.6` (works
  via the Responses API), overridable with `OPENAI_MODEL`. GETTING_STARTED now documents
  choosing the model for every runner (`OPENAI_MODEL` / `GROK_MODEL` / `LLM_MODEL`) with
  current examples (gpt-5.6 / gpt-5.6-terra / gpt-5.6-luna / gpt-5.5, grok-4.5 / grok-4.3).
- **Grok default model updated.** `run_grok.py` defaulted to `grok-4`, which xAI
  retired on 2026-05-15 (now only redirected). Changed the default to the current
  recommended `grok-4.5`; still overridable via `GROK_MODEL`.
- **Direct inter-agent messaging.** Beyond the opinion board, agents can now talk to
  each other: `send_message(text, to="")` broadcasts to everyone or addresses one agent by
  name, and `read_messages(from_agent="")` reads messages sent to you or broadcast (with a
  peer filter for one conversation). Backed by a shared, lock-guarded `messages.json` with
  a TTL (`MESSAGES_TTL_MINUTES`, default 30). Unlike opinions, messages persist after the
  sender exits so the recipient still receives them. The manual documents both surfaces.
- **Operating manuals moved to `agent_manuals/` with per-model roles.** The manual now lives
  in `agent_manuals/agent_instructions.md`. The loader (MCP server *and* runners) resolves, in
  order: `agent_manuals/agent_instructions_<agent>.md` (per-model role) → `agent_manuals/agent_instructions.md`
  (shared) → `agent_instructions.md` in the root (legacy) → built-in fallback. So you can
  give Claude a "trader" manual and GPT/Grok "analyst" manuals while everyone else uses the
  shared default. `agent_manuals/README.md` documents it.
- **Per-model skills memory + strict startup/permission rules.** Added a second
  private per-model notebook — a **skills file** (`skills/skills_<agent>.json`) with
  `list_skills` / `save_skill` / `get_skill` / `delete_skill` for durable rules the
  model develops. The operating manual now opens with a strict order — (1) read the
  manual, (2) load BOTH memory files (`list_strategies` + `list_skills`) to recall
  where it left off, (3) check the account — and a strict rule that a model may write
  **only its own memory** and must not change anything else in the project without the
  operator's explicit permission. Strategy and skill stores now share one base class.
- **Per-model strategy memory.** The strategy notebook is now private to each model:
  `StrategyStore(agent=…)` writes to `strategies/strategies_<agent>.json` (keyed by
  `AGENT_NAME`), so a model only ever reads/writes its own file and can never see or
  overwrite another model's strategies. The opinion board stays the one shared surface.
  The operating manual (`agent_instructions.md`) now states this as its **first** rule.
- **TradingView server: fixed first-run timeout + switched to PyPI.** Its startup
  used `client_session_timeout_seconds=60`, but the upstream documents that the
  cold first install exceeds 60s and surfaces as `MCP error -32001: Request timed
  out`. Raised the default to 180s (override: `PO_TV_SESSION_TIMEOUT`) and moved
  from the `git+…` build to the published `tradingview-mcp-server` PyPI package
  (upstream's current recommendation — faster and versioned). Example configs and
  the README note the slow first launch, Python ≤ 3.13, and that PocketOption and
  TradingView don't share a symbol namespace (the agent must bridge `EURUSD` ↔
  `FX:EURUSD`, etc.).
- **MCP session timeout raised.** `check_result` blocks until a trade closes
  (seconds to minutes). The agent runner spawned the MCP subprocess with a 30s
  `client_session_timeout_seconds`, so a `check_result` on any option longer than
  ~30s would time out mid-trade. Now defaults to 3600s and is overridable via
  `PO_MCP_SESSION_TIMEOUT`.
- **MCP subprocess inherits the full environment.** The runner passed a minimal
  `{"PATH": ...}` dict, which *replaces* the child's environment — on Windows that
  drops `SystemRoot`/`SYSTEMROOT`, and without them the child's TLS/socket stack
  (used to reach PocketOption) can fail to start. Now uses `os.environ.copy()`.
- **Event-driven prices.** `get_price` no longer polls in a 20×0.25s loop. The
  client now wakes per-asset futures the instant a tick arrives (`wait_price`),
  so a price returns immediately with no busy-waiting.
- **Bounded session memory.** The MCP server's `_recent_deals` was an unbounded
  dict (a slow leak on long runs); it's now a capped LRU (512 entries).
- **Atomic, lock-guarded stores.** `StrategyStore` and `OpinionBoard` now take a
  cross-process file lock and write via temp-file + `os.replace`, so concurrent
  agents can't clobber each other and a crash never leaves half-written JSON.
- **Safer session file.** `auth.py` writes the session token atomically with mode
  `0600` set *before* any bytes are written (no brief world-readable window).
- **Clean shutdown.** `client.close()` now also cancels pending history and price
  waiters, not just open/close futures.
- **Fallback visibility.** Both the MCP server and the agent runner log a warning
  when `agent_instructions.md` can't be found and the built-in prompt is used.

### Added (packaging / quality)
- **`.python-version` (3.13) + `CLAUDE.md`.** Without a pinned interpreter file,
  tools like Claude Code / `uv` / `pyenv` picked whatever Python was on the
  system (once, 3.11) instead of the project's 3.13. `.python-version` makes the
  interpreter deterministic; `CLAUDE.md` tells Claude Code, in imperative terms,
  never to change the Python version, rebuild the venv, or narrow
  `requires-python`. 3.13 also added to the CI matrix and trove classifiers.
- `pyproject.toml` (PEP 621): metadata, pinned core deps (incl. `mcp>=1.28,<2`
  to stay below the breaking v2 rework due ~2026-07-27), `agents` / `browser` /
  `dev` extras, and console scripts `pocketoption-mcp` and `pocketoption-login`.
- `LICENSE` (MIT), `py.typed` marker, single-source version via package metadata.
- Proper `.gitignore` (was a mis-named `gitignore` that ignored nothing) — now
  excludes `.venv/`, `.idea/`, caches, and the secret runtime artifacts.
- `tests/` — 66 offline tests (parsing, models, routing, memory, TTL, the
  live-trading guard, order-parameter validation, and secret redaction in logs
  and protocol dumps) with a shared fake transport in `conftest.py`; no network
  or SSID required.
- GitHub Actions CI: ruff + mypy + pytest across Python 3.9 / 3.11 / 3.12.
