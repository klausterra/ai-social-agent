# Cloudflare Tunnel — marketing.hipercube.ia.br

O `cloudflared` roda no **LXC 162** (marketing, `10.0.77.111`) com tunnel dedicado (token no dashboard Zero Trust).

## Instalação no LXC 162

```bash
# No host Proxmox xeon (10.0.77.5)
pct pull 161 /usr/bin/cloudflared /tmp/cloudflared-162
pct push 162 /tmp/cloudflared-162 /usr/bin/cloudflared
pct exec 162 -- chmod +x /usr/bin/cloudflared

# Token gerado em Zero Trust → Networks → Tunnels → <tunnel marketing>
pct exec 162 -- cloudflared service install <TOKEN>
pct exec 162 -- systemctl enable --now cloudflared
pct exec 162 -- systemctl status cloudflared
```

Binário copiado do LXC 161 (`cloudflared` 2026.6.1 em `/usr/bin/cloudflared`).

## Hostnames do tunnel (LXC 162)

Configurar no dashboard Zero Trust → tunnel do marketing:

| Hostname | Service |
|----------|---------|
| `marketing.hipercube.ia.br` | `http://localhost:80` |
| `n8nmarketing.hipercube.ia.br` | `http://localhost:5678` |

> **Hostname canônico do n8n:** `n8nmarketing.hipercube.ia.br` (escolha deliberada para evitar conflito com o tunnel antigo no LXC 161).
>
> **Conflito legado:** o LXC 161 ainda tem `cloudflared` ativo com `n8n.hipercube.ia.br` → `localhost:5678` (n8n parado → **502**). Desativar no 161:
> `pct exec 161 -- systemctl stop cloudflared && pct exec 161 -- systemctl disable cloudflared`
>
> Opcional: migrar DNS/tunnel para `n8n.hipercube.ia.br` no 162 após desativar o 161.

## Firebase Auth

No [Firebase Console](https://console.firebase.google.com/) → Authentication → Settings → **Authorized domains**:

- Adicionar: `marketing.hipercube.ia.br`

## Verificação

```bash
curl -s http://10.0.77.111/api/health
curl -sI https://marketing.hipercube.ia.br/api/health
curl -s https://n8nmarketing.hipercube.ia.br/healthz/readiness
curl -s -X POST https://n8nmarketing.hipercube.ia.br/webhook/ai-social-post -H "Content-Type: application/json" -d '{}'
```
