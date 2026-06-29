"""Atualiza LINKEDIN_ACCESS_TOKEN no LXC do n8n via SSH."""
import sys
import time

import paramiko

from config import N8N_LXC_ID, SSH_KEY, SSH_XEON_HOST

TOKEN = sys.argv[1] if len(sys.argv) > 1 else ""

if not TOKEN:
    print("Uso: python _update_linkedin_token.py <TOKEN>")
    sys.exit(1)

xeon = paramiko.SSHClient()
xeon.set_missing_host_key_policy(paramiko.AutoAddPolicy())
xeon.connect(
    hostname=SSH_XEON_HOST,
    port=22,
    username="root",
    key_filename=SSH_KEY,
    timeout=15,
    look_for_keys=False,
    allow_agent=False,
)


def pct(cmd: str) -> str:
    _, stdout, stderr = xeon.exec_command(f"pct exec {N8N_LXC_ID} -- {cmd}", timeout=30)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if err:
        print(err)
    return out


content = pct("cat /opt/n8n.env")
lines = []
for line in content.splitlines():
    if line.startswith("LINKEDIN_ACCESS_TOKEN="):
        lines.append(f"LINKEDIN_ACCESS_TOKEN={TOKEN}")
    else:
        lines.append(line)
if not any(l.startswith("LINKEDIN_ACCESS_TOKEN=") for l in lines):
    lines.append(f"LINKEDIN_ACCESS_TOKEN={TOKEN}")
new_content = "\n".join(lines) + "\n"

pct(f"bash -c 'cat > /opt/n8n.env << \"EOF\"\n{new_content}EOF'")
pct("systemctl restart n8n")
time.sleep(4)
print(f"N8N (LXC {N8N_LXC_ID}):", pct("systemctl is-active n8n"))
print("Token atualizado (prefixo):", TOKEN[:12] + "...")
xeon.close()
