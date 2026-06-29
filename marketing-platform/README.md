# Marketing Platform — Hipercube

Painel admin em `https://marketing.hipercube.ia.br` para postagens IA (Instagram + LinkedIn).

## Stack

- **LXC 162** (`marketing`, `10.0.77.111`) no Proxmox xeon `10.0.77.5`
- **FastAPI** + SQLite (`/var/lib/marketing/marketing.db`)
- **React** (Vite) + Firebase Auth (mesmo projeto da Academy)
- **nginx** — static + proxy `/api`
- **Agente** — `run_daily_post.py` via cron 3x/dia

## Deploy

```powershell
# 1. Criar LXC (uma vez)
scp provision/create-lxc-162.sh root@10.0.77.5:/tmp/
ssh root@10.0.77.5 "sed -i 's/\r$//' /tmp/create-lxc-162.sh && bash /tmp/create-lxc-162.sh"

# 2. Firebase — copie NEXT_PUBLIC_FIREBASE_* → VITE_FIREBASE_* em frontend/.env.production

# 3. Deploy completo
cd marketing-platform/deploy
.\deploy.ps1
```

## Cloudflare Tunnel

Ver `provision/TUNNEL-marketing.md` — rota `marketing.hipercube.ia.br` → `http://10.0.77.111:80`.

## Firebase Console

Authorized domains: adicionar `marketing.hipercube.ia.br`.

## Arquivos de config no LXC

| Arquivo | Função |
|---------|--------|
| `/opt/marketing/marketing.env` | API, Firebase project ID, N8N |
| `/opt/ai-social-agent/.env` | Agente (Gemini, SSH imagens) |

## API

- `GET /api/health` — público
- `GET /api/stats` — Bearer Firebase ID token
- `POST /api/trigger` — dispara post manual
- `POST /api/webhook/n8n` — header `X-Webhook-Secret`
