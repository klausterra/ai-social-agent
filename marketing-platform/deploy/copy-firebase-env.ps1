# Copia NEXT_PUBLIC_FIREBASE_* de hipercube/.env.local para marketing frontend
param(
  [string]$HipercubeRoot = "C:\Cursor\hipercube",
  [string]$OutFile = "C:\Cursor\ai-social-agent\marketing-platform\frontend\.env.production",
  [switch]$Diagnose
)

function Show-FirebaseDiagnostics {
  Write-Host "==> Diagnóstico Firebase (hipercube.ia.br/academy/debug-env)"
  try {
    $html = (Invoke-WebRequest -Uri "https://hipercube.ia.br/academy/debug-env" -UseBasicParsing).Content
    $keys = @(
      "NEXT_PUBLIC_FIREBASE_API_KEY",
      "NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN",
      "NEXT_PUBLIC_FIREBASE_PROJECT_ID",
      "NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET",
      "NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID",
      "NEXT_PUBLIC_FIREBASE_APP_ID"
    )
    foreach ($key in $keys) {
      $pattern = "$key[\s\S]{0,500}?font-mono[^>]*>([^<]+)<[\s\S]{0,120}?Tamanho detectado no build:\s*<!--\s*-->\s*(\d+)"
      if ($html -match $pattern) {
        Write-Host "  $key masked=$($Matches[1].Trim()) len=$($Matches[2])"
      }
    }
    Write-Host ""
    Write-Host "As variáveis existem no servidor SSR, mas NÃO aparecem nos chunks JS do cliente."
    Write-Host "Copie os valores completos do Cloudflare Pages (conta Hipercube) ou Firebase Console."
    Write-Host "Preencha: $HipercubeRoot\.env.local"
  } catch {
    Write-Warning "Não foi possível consultar debug-env: $_"
  }
}

if ($Diagnose) {
  Show-FirebaseDiagnostics
  return
}

$src = Join-Path $HipercubeRoot ".env.local"
if (-not (Test-Path $src)) {
  Show-FirebaseDiagnostics
  Write-Error "Crie $src com NEXT_PUBLIC_FIREBASE_* (Cloudflare Pages do projeto hipercube ou Firebase Console)"
}

$map = @{
  "NEXT_PUBLIC_FIREBASE_API_KEY" = "VITE_FIREBASE_API_KEY"
  "NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN" = "VITE_FIREBASE_AUTH_DOMAIN"
  "NEXT_PUBLIC_FIREBASE_PROJECT_ID" = "VITE_FIREBASE_PROJECT_ID"
  "NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET" = "VITE_FIREBASE_STORAGE_BUCKET"
  "NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID" = "VITE_FIREBASE_MESSAGING_SENDER_ID"
  "NEXT_PUBLIC_FIREBASE_APP_ID" = "VITE_FIREBASE_APP_ID"
}

$lines = @()
Get-Content $src | ForEach-Object {
  foreach ($k in $map.Keys) {
    if ($_ -match "^$k=(.+)$") {
      $lines += "$($map[$k])=$($Matches[1])"
    }
  }
}

if ($lines.Count -lt 6) {
  Write-Warning "Apenas $($lines.Count)/6 variáveis encontradas em $src"
}

$lines | Set-Content $OutFile
Write-Host "Gerado: $OutFile"

# Também sugere FIREBASE_PROJECT_ID para o backend
$proj = ($lines | Where-Object { $_ -match '^VITE_FIREBASE_PROJECT_ID=' }) -replace '^VITE_FIREBASE_PROJECT_ID=',''
if ($proj) {
  Write-Host "Defina no LXC: FIREBASE_PROJECT_ID=$proj em /opt/marketing/marketing.env"
}
