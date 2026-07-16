"""
run_any.py — run the PocketOption trading agent with ANY OpenAI-compatible LLM.

Works with anything that speaks the OpenAI API: DeepSeek, Together, OpenRouter,
Mistral, a local model via Ollama or LM Studio, etc. You just point it at the
right URL, key and model name.

1. pip install openai-agents
2. Set the four values (PowerShell examples):

   # DeepSeek
   $env:LLM_BASE_URL='https://api.deepseek.com/v1'
   $env:LLM_API_KEY='sk-...'
   $env:LLM_MODEL='deepseek-chat'

   # OpenRouter (many models behind one key)
   $env:LLM_BASE_URL='https://openrouter.ai/api/v1'
   $env:LLM_API_KEY='sk-or-...'
   $env:LLM_MODEL='meta-llama/llama-3.1-70b-instruct'

   # Local model via Ollama (no key needed — use any placeholder)
   $env:LLM_BASE_URL='http://localhost:11434/v1'
   $env:LLM_API_KEY='ollama'
   $env:LLM_MODEL='llama3.1'

   # ...and your PocketOption DEMO session:
   $env:PO_SSID='42["auth",{...}]'

3. python run_any.py

Note: the model must support tool/function calling, or it won't be able to trade.
Trading stays on DEMO unless the MCP server is started with PO_ALLOW_REAL=1.
"""
import asyncio
import os

# Name this agent for the shared opinion board (defaults to the model name).
os.environ.setdefault("AGENT_NAME", os.environ.get("LLM_MODEL", "llm"))

from agents import OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI

from cmp_server_pocket_option_2026._agent_common import run_repl

base_url = os.environ.get("LLM_BASE_URL")
api_key = os.environ.get("LLM_API_KEY")
model_name = os.environ.get("LLM_MODEL")

if not (base_url and api_key and model_name):
    raise SystemExit(
        "Set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL (any OpenAI-compatible API). "
        "See the examples at the top of this file."
    )

set_tracing_disabled(True)  # third-party endpoints have no OpenAI tracing

_client = AsyncOpenAI(base_url=base_url, api_key=api_key)
MODEL = OpenAIChatCompletionsModel(model=model_name, openai_client=_client)

if __name__ == "__main__":
    asyncio.run(run_repl(MODEL))
