"""Verifica credenciais e conectividade do pipeline."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

import httpx

from config import (
    GEMINI_API_KEY,
    INSTAGRAM_ACCOUNT_ID,
    LINKEDIN_PERSON_ID,
    N8N_BASE_URL,
    N8N_API_KEY,
    N8N_WEBHOOK_URL,
    PUBLIC_IMAGE_BASE,
)


def check(name: str, ok: bool, detail: str = "") -> None:
    icon = "OK" if ok else "FALHA"
    line = f"[{icon}] {name}"
    if detail:
        line += f" — {detail}"
    print(line)


def main() -> None:
    # Gemini
    try:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
        )
        body = json.dumps({"contents": [{"parts": [{"text": "ping"}]}]}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=20)
        check("Gemini API", True)
    except Exception as exc:
        check("Gemini API", False, str(exc))

    # Imagens públicas
    try:
        r = httpx.get(f"{PUBLIC_IMAGE_BASE}/", timeout=15, follow_redirects=True)
        check("CDN imagens", r.status_code < 500, f"HTTP {r.status_code}")
    except Exception as exc:
        check("CDN imagens", False, str(exc))

    # N8N API
    if N8N_API_KEY:
        try:
            r = httpx.get(
                f"{N8N_BASE_URL}/api/v1/workflows",
                headers={"X-N8N-API-KEY": N8N_API_KEY},
                timeout=20,
            )
            check("N8N API", r.status_code == 200, f"{len(r.json().get('data', []))} workflows")
        except Exception as exc:
            check("N8N API", False, str(exc))
    else:
        check("N8N API", False, "N8N_API_KEY ausente no .env")

    # Webhook (HEAD/GET pode falhar — só testa reachability)
    try:
        r = httpx.get(N8N_WEBHOOK_URL.replace("/webhook/", "/webhook-test/"), timeout=15)
        check("N8N webhook host", r.status_code < 500, N8N_WEBHOOK_URL)
    except Exception as exc:
        check("N8N webhook host", False, str(exc))

    # Instagram — token fica no servidor N8N
    print("\nInstagram: valide o token em /opt/n8n.env no LXC 161.")
    print(f"  Account ID esperado: {INSTAGRAM_ACCOUNT_ID}")
    print("  O token EAA do Graph Explorer precisa ser da conta @hipercubebr (Gerar token no Meta).")

    print(f"\nLinkedIn person ID configurado: {LINKEDIN_PERSON_ID}")


if __name__ == "__main__":
    main()
