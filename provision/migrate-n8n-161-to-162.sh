#!/bin/bash
# Migra n8n do LXC 161 → LXC 162 (dados + env + workflow)
# Executar no host Proxmox xeon como root
set -euo pipefail

SRC=161
DST=162
STAGING=/tmp/n8n-migrate

echo "==> Parar n8n no LXC ${SRC} (cópia consistente do SQLite)"
pct exec "$SRC" -- systemctl stop n8n
sleep 2

echo "==> Empacotar /.n8n e /opt/n8n.env"
mkdir -p "$STAGING"
pct exec "$SRC" -- bash -c 'cd / && tar czf /tmp/n8n-bundle.tar.gz .n8n opt/n8n.env'
pct pull "$SRC" /tmp/n8n-bundle.tar.gz "$STAGING/n8n-bundle.tar.gz"

echo "==> Instalar n8n no destino (se necessário)"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
bash "$SCRIPT_DIR/install-n8n-162.sh"

echo "==> Restaurar dados no LXC ${DST}"
pct push "$DST" "$STAGING/n8n-bundle.tar.gz" /tmp/n8n-bundle.tar.gz
pct exec "$DST" -- bash -c 'cd / && tar xzf /tmp/n8n-bundle.tar.gz && rm /tmp/n8n-bundle.tar.gz'

echo "==> Ajustar N8N_HOST para 10.0.77.111"
pct exec "$DST" -- sed -i 's/N8N_HOST=10.0.77.110/N8N_HOST=10.0.77.111/' /opt/n8n.env

echo "==> Iniciar n8n no LXC ${DST}"
pct exec "$DST" -- systemctl restart n8n
sleep 6

echo "==> Health check"
pct exec "$DST" -- curl -sf http://127.0.0.1:5678/healthz/readiness && echo " n8n OK" || echo " n8n FALHOU"
pct exec "$DST" -- systemctl is-active n8n

echo ""
echo "Migração concluída."
echo "Atualize o Cloudflare Tunnel: n8nmarketing.hipercube.ia.br → http://localhost:5678 (LXC 162)"
echo "LXC ${SRC} permanece com imagens (nginx :8080); n8n desligado lá."
echo "Reative manualmente no 161 só se precisar rollback: pct exec ${SRC} -- systemctl start n8n"
