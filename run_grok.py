"""
run_grok.py — run the PocketOption trading agent with Grok (xAI).

Grok's API is OpenAI-compatible, so it reuses the exact same agent and MCP
server; only the client differs.

1. pip install openai-agents
2. Set your keys (PowerShell):
       $env:XAI_API_KEY='xai-...'          # from console.x.ai
       $env:PO_SSID='42["auth",{...}]'     # your PocketOption DEMO session
3. python run_grok.py

Then chat with it. Type 'exit' to quit. Trading stays on DEMO unless the MCP
server is started with PO_ALLOW_REAL=1.
"""
import asyncio
import os

# Name this agent so it can be told apart on the shared opinion board.
os.environ.setdefault("AGENT_NAME", "grok")

from agents import OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI

from cmp_server_pocket_option_2026._agent_common import run_repl

if not os.environ.get("XAI_API_KEY"):
    raise SystemExit("Set XAI_API_KEY first (create one at console.x.ai).")

set_tracing_disabled(True)  # xAI has no tracing endpoint; avoids noisy warnings

_client = AsyncOpenAI(base_url="https://api.x.ai/v1", api_key=os.environ["XAI_API_KEY"])
MODEL = OpenAIChatCompletionsModel(
    # Default to xAI's current recommended model. `grok-4` was retired on
    # 2026-05-15 (only redirected now); grok-4.5 is the current Code/Chat model.
    # Override with GROK_MODEL if you prefer another (e.g. grok-4.3, grok-4-1-fast).
    model=os.environ.get("GROK_MODEL", "grok-4.5"),
    openai_client=_client,
)

if __name__ == "__main__":
    asyncio.run(run_repl(MODEL))
