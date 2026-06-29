# Deploy marketing platform para LXC 162 no xeon
param(
    [string]$XeonHost = "10.0.77.5",
    [int]$LxcId = 162,
    [string]$SshKey = "$env:USERPROFILE\.ssh\id_ed25519"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Platform = Join-Path $Root "marketing-platform"
$Agent = $Root

Write-Host "==> Build frontend"
$feDir = Join-Path $Platform "frontend"
$envFile = Join-Path $feDir ".env.production"
if (-not (Test-Path $envFile)) {
    Write-Warning "Crie $envFile com VITE_FIREBASE_* (copie de hipercube NEXT_PUBLIC_FIREBASE_*)"
    Write-Warning "Pulando build do frontend."
} else {
    Push-Location $feDir
    if (-not (Test-Path node_modules)) { npm install }
    npm run build
    Pop-Location
}

Write-Host "==> Sync para xeon (staging)"
$staging = "/tmp/marketing-deploy"
ssh -i $SshKey root@$XeonHost "rm -rf $staging && mkdir -p $staging"

# tarball via scp folders
$tar = Join-Path $env:TEMP "marketing-deploy.tar"
if (Test-Path $tar) { Remove-Item $tar }
Push-Location $Platform
tar -cf $tar backend deploy
Pop-Location
Push-Location $Agent
tar -rf $tar --exclude=.env --exclude=__pycache__ scripts requirements.txt provision
if (Test-Path "C:\Claude\propostas\hipercube_logo.png") {
    New-Item -ItemType Directory -Force -Path (Join-Path $env:TEMP "agent-assets") | Out-Null
    Copy-Item "C:\Claude\propostas\hipercube_logo.png" (Join-Path $env:TEMP "agent-assets\hipercube_logo.png")
    Push-Location (Join-Path $env:TEMP "agent-assets")
    tar -rf $tar hipercube_logo.png
    Pop-Location
}
Pop-Location

scp -i $SshKey $tar "root@${XeonHost}:${staging}/bundle.tar"
if (Test-Path (Join-Path $feDir "dist")) {
    scp -i $SshKey -r (Join-Path $feDir "dist\*") "root@${XeonHost}:${staging}/dist/"
}

Write-Host "==> Instalar no LXC $LxcId"
$remote = @"
set -e
pct exec $LxcId -- mkdir -p /opt/marketing /opt/ai-social-agent/assets /var/www/marketing
pct push $LxcId ${staging}/bundle.tar /tmp/bundle.tar
pct exec $LxcId -- bash -c 'cd /tmp && tar -xf bundle.tar && cp -r backend deploy /opt/marketing/ && cp -r scripts requirements.txt /opt/ai-social-agent/ && cp hipercube_logo.png /opt/ai-social-agent/assets/ 2>/dev/null || true && chmod +x /opt/marketing/deploy/install-lxc.sh'
if pct exec $LxcId -- test -d ${staging}/dist 2>/dev/null; then
  pct push $LxcId ${staging}/dist /var/www/marketing --recursive 2>/dev/null || true
fi
pct exec $LxcId -- bash /opt/marketing/deploy/install-lxc.sh
"@

# push dist separately if exists
if (Test-Path (Join-Path $feDir "dist")) {
    ssh -i $SshKey root@$XeonHost "mkdir -p ${staging}/dist"
    scp -i $SshKey -r (Join-Path $feDir "dist\*") "root@${XeonHost}:${staging}/dist/"
    ssh -i $SshKey root@$XeonHost "pct exec $LxcId -- rm -rf /var/www/marketing/*"
    Get-ChildItem (Join-Path $feDir "dist") | ForEach-Object {
        scp -i $SshKey -r $_.FullName "root@${XeonHost}:/tmp/dist-item/"
        ssh -i $SshKey root@$XeonHost "pct push $LxcId /tmp/dist-item/$($_.Name) /var/www/marketing/$($_.Name)"
    }
}

ssh -i $SshKey root@$XeonHost "bash -s" <<< $remote

Write-Host "Deploy enviado. Configure /opt/marketing/marketing.env e /opt/ai-social-agent/.env no LXC."
Write-Host "Adicione rota Cloudflare: marketing.hipercube.ia.br -> http://10.0.77.111:80"
