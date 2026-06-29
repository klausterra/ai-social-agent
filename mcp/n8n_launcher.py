"""Launcher MCP N8N — carrega .env do ai-social-agent antes de iniciar o servidor."""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

from dotenv import load_dotenv

AGENT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(AGENT_ROOT / ".env")

os.environ.setdefault("N8N_BASE_URL", "https://n8nmarketing.hipercube.ia.br")
if not os.environ.get("N8N_API_KEY"):
    print("AVISO: N8N_API_KEY ausente em ai-social-agent/.env", file=sys.stderr)

N8N_MCP = Path.home() / "n8n_mcp" / "server.py"
if not N8N_MCP.exists():
  print(f"AVISO: {N8N_MCP} não encontrado", file=sys.stderr)
  sys.exit(1)

runpy.run_path(str(N8N_MCP), run_name="__main__")
