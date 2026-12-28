param(
    [Parameter(Mandatory = $true)]
    [string]$RepoUrl
)

$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectDir

if (-not (Test-Path (Join-Path $ProjectDir ".git"))) {
    git init -b main
} else {
    git branch -M main
}

git add .
$status = git status --porcelain
if ($status) {
    git commit -m "feat: initial release of copyright-safe EmbedPulse engineering platform"
}

$remotes = git remote
if ($remotes -contains "origin") {
    git remote set-url origin $RepoUrl
} else {
    git remote add origin $RepoUrl
}

git push -u origin main
Write-Host ""
Write-Host "✅ GitHub'a basariyla yuklendi!" -ForegroundColor Green
Write-Host "Simdi GitHub deponda: Settings -> Pages -> Source kismini 'GitHub Actions' olarak secmen yeterli!" -ForegroundColor Cyan
