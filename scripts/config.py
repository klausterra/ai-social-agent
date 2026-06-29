"""Carrega configuração a partir de .env na raiz do projeto."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def env(key: str, default: str = "") -> str:
    return os.environ.get(key, default).strip()


GEMINI_API_KEY = env("GEMINI_API_KEY")
N8N_WEBHOOK_URL = env("N8N_WEBHOOK_URL", "https://n8nmarketing.hipercube.ia.br/webhook/ai-social-post")
N8N_BASE_URL = env("N8N_BASE_URL", "https://n8nmarketing.hipercube.ia.br")
N8N_API_KEY = env("N8N_API_KEY")
INSTAGRAM_ACCOUNT_ID = env("INSTAGRAM_ACCOUNT_ID", "17841419039013257")
LINKEDIN_PERSON_ID = env("LINKEDIN_PERSON_ID", "LyrqtuYI-5")
LOGO_PATH = env("LOGO_PATH", r"C:\Claude\propostas\hipercube_logo.png")
OUTPUT_DIR = env("OUTPUT_DIR", r"C:\Claude\propostas")
PUBLIC_IMAGE_BASE = env("PUBLIC_IMAGE_BASE", "https://imagens.hipercube.ia.br")
SSH_KEY = env("SSH_KEY", r"C:\Users\klaus\.ssh\id_ed25519")
SSH_XEON_HOST = env("SSH_XEON_HOST", "10.0.77.5")
SSH_LXC_ID = env("SSH_LXC_ID", "161")  # imagens nginx
N8N_LXC_ID = env("N8N_LXC_ID", "162")  # n8n + workflows
REMOTE_IMAGE_DIR = env("REMOTE_IMAGE_DIR", "/var/www/ai-images")
IMAGE_MODEL = env("IMAGE_MODEL", "imagen-4.0-fast-generate-001")
TEXT_MODEL = env("TEXT_MODEL", "gemini-2.0-flash")
