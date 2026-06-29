> **Repositorio canonico:** use [hipercube-marketing](https://github.com/klausterra/hipercube-marketing) (`C:\Cursor\hipercube-marketing`). Este repo (`ai-social-agent`) permanece como espelho legado; novos commits devem ir para `hipercube-marketing`.


## Arquitetura

```
Windows (Cursor / Task Scheduler)
  run_daily_post.py
    → RSS notícias
    → Gemini (texto)
    → Imagen 4 + logo (generate_ai_post.py)
    → imagens.hipercube.ia.br
    → N8N webhook
        → Instagram Graph API
        → LinkedIn API
```

## Relação com o site Hipercube

O **frontend** do painel de marketing vive no repositório [hipercube](https://github.com/klausterra/hipercube) em `src/app/marketing/` (Next.js, rotas `/marketing`). Este repositório contém o **backend**, scripts de automação, deploy LXC e provisionamento.

| Camada | Repositório | URL |
|--------|-------------|-----|
| UI marketing | `hipercube` | `https://hipercube.ia.br/marketing` |
| API marketing | este repo (`marketing-platform/backend`) | `https://marketing.hipercube.ia.br/api` |

No servidor (LXC 162), os paths de produção **não mudam**: `/opt/ai-social-agent` e `/opt/marketing`.

## Setup rápido

```powershell
cd C:\Cursor\hipercube-marketing
copy .env.example .env   # se ainda não existir
pip install -r requirements.txt
cd scripts
python verify_credentials.py
python run_daily_post.py --test
```

## Agendamento 3x/dia

```powershell
.\install-scheduler.ps1
```

Horários: **08:30**, **13:30**, **18:30** (America/Sao_Paulo).

## Infra (Proxmox xeon 10.0.77.5)

| LXC | IP | Serviços |
|-----|-----|----------|
| **161** | 10.0.77.110 | CDN imagens (`imagens.hipercube.ia.br`), cloudflared |
| **162** | 10.0.77.111 | **n8n** (`n8nmarketing.hipercube.ia.br`), marketing-api, painel admin |

Migração n8n 161→162: `provision/migrate-n8n-161-to-162.sh`

## Credenciais

| Variável | Onde |
|----------|------|
| `GEMINI_API_KEY` | Google AI Studio |
| `N8N_API_KEY` | N8N → Settings → API |
| Instagram token | `/opt/n8n.env` no **LXC 162** (via `_update_n8n_token.py`) |
| LinkedIn token | `/opt/n8n.env` no **LXC 162** |

### Instagram — ponto crítico

O token do **Graph API Explorer** (login pessoal Klaus) **não** acessa @hipercubebr.

Gere o token em:
`developers.facebook.com` → AI Social Hipercube → Instagram API setup → **Gerar token** (login @hipercubebr).

Depois:
```powershell
python scripts/_update_n8n_token.py "TOKEN_AQUI"
```

## No Cursor

- Comando: `/ai-social-post`
- MCP N8N: ferramentas `n8n_*` após reiniciar o Cursor

## Segurança

- Nunca commite `.env`
- Regenere tokens expostos em chat
- Tokens Instagram expiram (~60 dias)
