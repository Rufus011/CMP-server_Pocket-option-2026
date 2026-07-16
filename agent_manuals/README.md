# agent_manuals/ — operating manuals for the trading models

The model's **operating manual** (system prompt) lives here. Both the MCP server and
the `run_*.py` runners load it from this folder.

## Resolution order

For a model whose `AGENT_NAME` is e.g. `gpt`, the loader picks the **first** file that
exists:

1. `agent_manuals/agent_instructions_gpt.md` — **per-model** manual (give one model its own role)
2. `agent_manuals/agent_instructions.md` — the **shared default** manual (used by everyone else)
3. `../agent_instructions.md` — legacy location in the project root (backward compatible)
4. a short built-in fallback baked into the code (only if none of the above exist)

## Give a model its own role

Want Claude to trade while GPT and Grok only analyse? Drop role-specific files here:

- `agent_instructions_claude.md` — "You are the **trader**. Read the board, place trades…"
- `agent_instructions_gpt.md`    — "You are an **analyst**. Post opinions, never trade…"
- `agent_instructions_grok.md`   — "You are an **analyst**…"

Anyone without a personal file falls back to the shared `agent_instructions.md`.
The `AGENT_NAME` is set per model (the runners set `gpt` / `grok`; Claude's is in the
MCP config). File names use a lowercased, filesystem-safe form of the name.
