# Migração N8N → LXC 162

## Cloudflare Tunnel (obrigatório após migração)

**Estado atual (2026-06-29):** `cloudflared` instalado no **LXC 162** com tunnel dedicado. Ver `TUNNEL-marketing.md`.

| Hostname | LXC 161 (antigo) | LXC 162 (novo) |
|----------|------------------|----------------|
| `n8n.hipercube.ia.br` | `localhost:5678` (n8n parado — **502**) | — (não configurado) |
| `n8nmarketing.hipercube.ia.br` | — | `localhost:5678` (n8n ativo) |
| `marketing.hipercube.ia.br` | — | `localhost:80` |
| `imagens.hipercube.ia.br` | `localhost:8080` | permanece no 161 |

**URL canônica do agente:** `https://n8nmarketing.hipercube.ia.br`

**Ação pendente:** parar `cloudflared` no LXC 161 para eliminar o 502 em `n8n.hipercube.ia.br`:

```bash
pct exec 161 -- systemctl stop cloudflared
pct exec 161 -- systemctl disable cloudflared
```

Se preferir o hostname curto `n8n.hipercube.ia.br`, adicione-o ao tunnel do 162 **após** desativar o 161 e atualize as variáveis `N8N_*` no projeto.

## Verificação

```bash
# No xeon
pct exec 162 -- systemctl status n8n cloudflared
pct exec 162 -- curl -s http://127.0.0.1:5678/healthz/readiness

# Externo
curl -sI https://n8nmarketing.hipercube.ia.br
curl -s https://n8nmarketing.hipercube.ia.br/healthz/readiness
curl -s -X POST https://n8nmarketing.hipercube.ia.br/webhook/ai-social-post -H "Content-Type: application/json" -d '{}'
```

## Rollback

```bash
pct exec 162 -- systemctl stop n8n
pct exec 161 -- systemctl start n8n
# Reverter tunnel para 10.0.77.110:5678
```
