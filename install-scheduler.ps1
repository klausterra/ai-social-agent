#Requires -Version 5.1
<#
.SYNOPSIS
  Instala 3 tarefas agendadas no Windows para posts de IA (8:30, 13:30, 18:30).
#>
$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
$Python = (Get-Command python).Source
$Script = Join-Path $ProjectRoot "scripts\run_daily_post.py"
$TaskName = "Hipercube-AI-Social-Post"
$Times = @("08:30", "13:30", "18:30")

foreach ($time in $Times) {
    $name = "$TaskName-$($time.Replace(':',''))"
    $existing = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
    }

    $action = New-ScheduledTaskAction -Execute $Python -Argument "`"$Script`"" -WorkingDirectory (Join-Path $ProjectRoot "scripts")
    $trigger = New-ScheduledTaskTrigger -Daily -At $time
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd -AllowStartIfOnBatteries
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Description "Post automático IA Hipercube ($time)" | Out-Null
    Write-Host "Tarefa criada: $name às $time"
}

Write-Host "`nConcluído. Teste manual:"
Write-Host "  cd `"$ProjectRoot\scripts`""
Write-Host "  python run_daily_post.py --test"
