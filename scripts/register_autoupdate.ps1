$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $PSScriptRoot
$MainPy = Join-Path $ProjectDir "main.py"
$PythonCmd = (Get-Command python -ErrorAction Stop).Source
$PythonDir = Split-Path -Parent $PythonCmd
$PythonwExe = Join-Path $PythonDir "pythonw.exe"
if (-not (Test-Path $PythonwExe)) {
    $PythonwExe = $PythonCmd
}

$TaskName = "EmbedPulse-Gunluk-OtoGuncelle"
$Action = New-ScheduledTaskAction -Execute $PythonwExe -Argument "`"$MainPy`" run --silent" -WorkingDirectory $ProjectDir
$TriggerDaily = New-ScheduledTaskTrigger -Daily -At "09:00"
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $TriggerDaily -Settings $Settings -Description "Antigravity kapali olsa bile EmbedPulse haberlerini gunluk otomatik gunceller." -Force | Out-Null
Write-Output "SCHEDULED_TASK_REGISTERED:$TaskName"
