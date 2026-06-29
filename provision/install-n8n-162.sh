#!/bin/bash
# Instala Node.js 24 + n8n no LXC 162 (marketing)
set -euo pipefail

VMID=162
N8N_VERSION="${N8N_VERSION:-2.27.4}"

echo "==> Node.js 24 + n8n ${N8N_VERSION} no LXC ${VMID}"
pct exec "$VMID" -- bash -c "
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  if ! command -v node >/dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_24.x | bash -
    apt-get install -y nodejs
  fi
  node -v
  npm install -g n8n@${N8N_VERSION}
  n8n --version
"

echo "==> systemd n8n.service"
pct exec "$VMID" -- bash -c 'cat > /etc/systemd/system/n8n.service << EOF
[Unit]
Description=n8n workflow automation
After=network.target

[Service]
Type=simple
EnvironmentFile=/opt/n8n.env
ExecStart=/usr/bin/n8n start
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable n8n
'

echo "Instalação n8n concluída. Configure /opt/n8n.env e /.n8n antes de iniciar."
