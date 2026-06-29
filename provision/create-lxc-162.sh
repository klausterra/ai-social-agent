#!/bin/bash
# Executar no host Proxmox xeon (10.0.77.5) como root
set -euo pipefail
VMID=162
HOSTNAME=marketing
IP=10.0.77.111/24
TEMPLATE=local:vztmpl/debian-12-standard_12.12-1_amd64.tar.zst
STORAGE=data

if pct status "$VMID" &>/dev/null; then
  echo "LXC $VMID já existe."
  pct config "$VMID" | grep -E 'hostname|net0|memory'
  exit 0
fi

pct create "$VMID" "$TEMPLATE" \
  --hostname "$HOSTNAME" \
  --memory 2048 \
  --cores 2 \
  --swap 512 \
  --rootfs "${STORAGE}:12" \
  --net0 "name=eth0,bridge=vmbr0,gw=10.0.77.1,ip=${IP},tag=77,type=veth" \
  --nameserver 1.1.1.1 \
  --searchdomain hipercube \
  --features nesting=1 \
  --unprivileged 1 \
  --onboot 1 \
  --tags marketing,automation

pct start "$VMID"
sleep 5
pct exec "$VMID" -- bash -c 'apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y curl ca-certificates gnupg'
echo "LXC $VMID ($HOSTNAME) criado em $IP"
