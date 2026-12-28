$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $PSScriptRoot
$LauncherPath = Join-Path $ProjectDir "baslat.pyw"
$PythonCmd = (Get-Command python -ErrorAction Stop).Source
$PythonDir = Split-Path -Parent $PythonCmd
$PythonwExe = Join-Path $PythonDir "pythonw.exe"
if (-not (Test-Path $PythonwExe)) {
    $PythonwExe = $PythonCmd
}

$DesktopCandidates = @(
    [Environment]::GetFolderPath("Desktop"),
    (Join-Path $env:USERPROFILE "Desktop")
) | Select-Object -Unique

$WshShell = New-Object -ComObject WScript.Shell
foreach ($DesktopDir in $DesktopCandidates) {
    if ($DesktopDir -and (Test-Path $DesktopDir)) {
        $ShortcutPath = Join-Path $DesktopDir "EmbedPulse Mühendislik Bülteni.lnk"
        $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
        $Shortcut.TargetPath = $PythonwExe
        $Shortcut.Arguments = "`"$LauncherPath`""
        $Shortcut.WorkingDirectory = $ProjectDir
        $Shortcut.Description = "Gömülü Sistemler ve Yazılım Mühendisliği Günlük İstihbarat Uygulaması"
        $Shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
        $Shortcut.Save()
        Write-Output "SHORTCUT_CREATED:$ShortcutPath"
    }
}
