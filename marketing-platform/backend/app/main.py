from __future__ import annotations

import subprocess
import sys
from typing import Any

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from . import db
from .auth import get_current_user
from .settings import settings

router = APIRouter(prefix="/api", tags=["api"])


class PostIn(BaseModel):
    news_title: str | None = None
    news_summary: str | None = None
    source_url: str | None = None
    instagram_text: str | None = None
    linkedin_text: str | None = None
    image_url: str | None = None
    instagram_post_id: str | None = None
    linkedin_post_id: str | None = None
    status: str = "published"
    error: str | None = None


class ConfigIn(BaseModel):
    schedule_cron: str | None = None
    instagram_account: str | None = None
    instagram_account_id: str | None = None
    public_image_base: str | None = None
    enabled: str | None = None


class WebhookIn(BaseModel):
    instagram_text: str | None = None
    linkedin_text: str | None = None
    image_url: str | None = None
    news_title: str | None = None
    news_summary: str | None = None
    source_url: str | None = None
    instagram_post_id: str | None = None
    linkedin_post_id: str | None = None
    success: bool = True
    error: str | None = None


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "marketing-platform"}


@router.get("/stats")
def get_stats(_: dict = Depends(get_current_user)) -> dict[str, Any]:
    return db.stats()


@router.get("/posts")
def get_posts(limit: int = 50, _: dict = Depends(get_current_user)) -> list[dict[str, Any]]:
    return db.list_posts(limit=min(limit, 200))


@router.get("/posts/{post_id}")
def get_post(post_id: int, _: dict = Depends(get_current_user)) -> dict[str, Any]:
    post = db.get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post não encontrado")
    return post


@router.post("/posts")
def create_post(body: PostIn, _: dict = Depends(get_current_user)) -> dict[str, Any]:
    post_id = db.insert_post(body.model_dump())
    return {"id": post_id, **body.model_dump()}


@router.get("/config")
def get_config(_: dict = Depends(get_current_user)) -> dict[str, str]:
    return db.get_all_config()


@router.put("/config")
def update_config(body: ConfigIn, _: dict = Depends(get_current_user)) -> dict[str, str]:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    return db.set_config(updates)


@router.get("/runs")
def get_runs(_: dict = Depends(get_current_user)) -> list[dict[str, Any]]:
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT 30"
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/trigger")
def trigger_post(user: dict = Depends(get_current_user)) -> dict[str, Any]:
    cfg = db.get_all_config()
    if cfg.get("enabled", "true").lower() != "true":
        raise HTTPException(status_code=400, detail="Agendamento desabilitado na config")

    run_id = db.insert_run("running", f"triggered by {user.get('email', 'unknown')}")
    script = f"{settings.agent_root}/scripts/run_daily_post.py"
    try:
        result = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=f"{settings.agent_root}/scripts",
        )
        log = (result.stdout or "") + (result.stderr or "")
        status = "success" if result.returncode == 0 else "error"
        db.finish_run(run_id, status, log[-8000:])
        if result.returncode != 0:
            raise HTTPException(status_code=500, detail=log[-500:] or "Falha ao executar agente")
        return {"run_id": run_id, "status": status, "log_tail": log[-1500:]}
    except subprocess.TimeoutExpired:
        db.finish_run(run_id, "error", "timeout após 300s")
        raise HTTPException(status_code=504, detail="Timeout ao gerar post")


@router.post("/webhook/n8n")
def n8n_webhook(
    body: WebhookIn,
    x_webhook_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    if x_webhook_secret != settings.webhook_secret:
        raise HTTPException(status_code=401, detail="Webhook secret inválido")

    data = body.model_dump()
    status_name = "published" if body.success else "error"
    post_id = db.insert_post({**data, "status": status_name})
    return {"id": post_id, "status": status_name}


@router.get("/n8n/executions")
def n8n_executions(_: dict = Depends(get_current_user)) -> Any:
    if not settings.n8n_api_key:
        raise HTTPException(status_code=503, detail="N8N_API_KEY não configurada")
    with httpx.Client(timeout=30) as client:
        r = client.get(
            f"{settings.n8n_base_url}/api/v1/executions",
            headers={"X-N8N-API-KEY": settings.n8n_api_key},
            params={"limit": 15},
        )
        r.raise_for_status()
        return r.json()
