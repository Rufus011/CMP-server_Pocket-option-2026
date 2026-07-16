"""
run_gpt.py — run the PocketOption trading agent with GPT (OpenAI).

1. pip install openai-agents
2. Set your keys (PowerShell):
       $env:OPENAI_API_KEY='sk-...'        # from platform.openai.com
       $env:PO_SSID='42["auth",{...}]'     # your PocketOption DEMO session
3. python run_gpt.py

Then chat with it. Type 'exit' to quit. Trading stays on DEMO unless the MCP
server is started with PO_ALLOW_REAL=1.
"""
import asyncio
import os

# Name this agent so it can be told apart on the shared opinion board.
os.environ.setdefault("AGENT_NAME", "gpt")

from cmp_server_pocket_option_2026._agent_common import run_repl

if not os.environ.get("OPENAI_API_KEY"):
    raise SystemExit("Set OPENAI_API_KEY first (create one at platform.openai.com).")

# A plain model string uses OpenAI (via the Responses API) with your OPENAI_API_KEY.
# Default to a current model; override with OPENAI_MODEL, e.g. gpt-5.6-terra,
# gpt-5.6-luna, or gpt-5.5. (`gpt-4.1` still works but is a prior generation.)
MODEL = os.environ.get("OPENAI_MODEL", "gpt-5.6")

if __name__ == "__main__":
    asyncio.run(run_repl(MODEL))
