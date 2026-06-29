#!/bin/bash
# Executar dentro do LXC 162 (marketing) como root
set -euo pipefail

MARKETING_ROOT=/opt/marketing
AGENT_ROOT=/opt/ai-social-agent
VENV=/opt/marketing/venv

echo "==> Pacotes base"
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-venv python3-pip nginx curl cron rsync

echo "==> Diretórios"
mkdir -p "$MARKETING_ROOT" /var/lib/marketing /var/www/marketing /opt/marketing/logs
mkdir -p "$AGENT_ROOT/scripts" "$AGENT_ROOT/assets"

echo "==> Virtualenv"
python3 -m venv "$VENV"
"$VENV/bin/pip" install --upgrade pip wheel
"$VENV/bin/pip" install -r "$MARKETING_ROOT/backend/requirements.txt"
"$VENV/bin/pip" install -r "$AGENT_ROOT/requirements.txt"

echo "==> Env (crie /opt/marketing/marketing.env antes do primeiro start)"
if [[ ! -f /opt/marketing/marketing.env ]]; then
  cp "$MARKETING_ROOT/deploy/marketing.env.example" /opt/marketing/marketing.env
  echo "ATENÇÃO: edite /opt/marketing/marketing.env"
fi

echo "==> systemd marketing-api"
cp "$MARKETING_ROOT/deploy/marketing-api.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable marketing-api
systemctl restart marketing-api

echo "==> nginx"
cp "$MARKETING_ROOT/deploy/nginx-marketing.conf" /etc/nginx/sites-available/marketing
ln -sf /etc/nginx/sites-available/marketing /etc/nginx/sites-enabled/marketing
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable nginx
systemctl restart nginx

echo "==> cron agente (3x/dia)"
CRON_FILE=/etc/cron.d/ai-social-agent
cat > "$CRON_FILE" <<'CRON'
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
30 8,13,18 * * * root cd /opt/ai-social-agent/scripts && /opt/marketing/venv/bin/python run_daily_post.py >> /opt/marketing/logs/agent.log 2>&1
CRON
chmod 644 "$CRON_FILE"

echo "Instalação concluída. Frontend: /var/www/marketing"
