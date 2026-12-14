# Claude kit for Uncrowned. Run from the repo root.
#   powershell -ExecutionPolicy Bypass -File Tools\claude-kit.ps1           # install skills, git setup, tool check
#   powershell -ExecutionPolicy Bypass -File Tools\claude-kit.ps1 -Pack     # repack skills after improving one
# See Docs/ClaudeKit/README.md.

param([switch]$Pack)

$ErrorActionPreference = 'Stop'
$repo = (git rev-parse --show-toplevel).Trim()
Set-Location $repo
$zip = Join-Path $repo 'Docs\ClaudeKit\uncrowned-skills.zip'
$skillsDir = Join-Path $env:USERPROFILE '.claude\skills'
$kitSkills = 'balance-sim', 'pixel-art-pipeline', 'pixel-backdrops', 'pixel-boss-animation', 'humanizer'

Add-Type -AssemblyName System.IO.Compression.FileSystem

if ($Pack) {
    $tmp = Join-Path $env:TEMP ("uncrowned-kit-" + [guid]::NewGuid())
    New-Item -ItemType Directory $tmp | Out-Null
    foreach ($s in $kitSkills) {
        $from = Join-Path $skillsDir $s
        if (Test-Path $from) { Copy-Item $from (Join-Path $tmp $s) -Recurse }
        else { Write-Warning "skill $s not installed, skipped" }
    }
    $leak = Get-ChildItem $tmp -Recurse -File | Select-String -Pattern ([regex]::Escape($env:USERPROFILE.Replace('\', '/'))), ([regex]::Escape($env:USERPROFILE)) -List
    if ($leak) {
        $leak | ForEach-Object { Write-Warning "personal path in $($_.Path):$($_.LineNumber)" }
        Remove-Item $tmp -Recurse -Force
        throw "Replace personal paths with repo-relative ones, then pack again."
    }
    if (Test-Path $zip) { Remove-Item $zip }
    $z = [IO.Compression.ZipFile]::Open($zip, 'Create')
    try {
        Get-ChildItem $tmp -Recurse -File | ForEach-Object {
            $rel = $_.FullName.Substring($tmp.Length + 1).Replace('\', '/')
            [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $_.FullName, $rel) | Out-Null
        }
    } finally { $z.Dispose() }
    Remove-Item $tmp -Recurse -Force
    Write-Host "Packed $zip. Commit it so the other side gets the update."
    return
}

# --- 1. skills into ~/.claude/skills (existing ones are backed up first) ---
New-Item -ItemType Directory -Force $skillsDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$z = [IO.Compression.ZipFile]::OpenRead($zip)
try {
    $names = $z.Entries | ForEach-Object { ($_.FullName -split '/')[0] } | Sort-Object -Unique
    foreach ($n in $names) {
        $dest = Join-Path $skillsDir $n
        if (Test-Path $dest) {
            $bak = Join-Path $env:USERPROFILE ".claude\skills-backup-$stamp"
            New-Item -ItemType Directory -Force $bak | Out-Null
            Move-Item $dest (Join-Path $bak $n)
            Write-Host "backed up old $n to $bak"
        }
    }
    foreach ($e in $z.Entries) {
        if ($e.FullName.EndsWith('/')) { continue }
        $out = Join-Path $skillsDir ($e.FullName -replace '/', '\')
        New-Item -ItemType Directory -Force (Split-Path $out) | Out-Null
        [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $out, $true)
    }
    Write-Host "skills installed: $($names -join ', ')"
} finally { $z.Dispose() }

# --- 2. git merge drivers ---
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'Tools\setup-git.ps1')

# --- 3. tool check (reports only, installs nothing) ---
$missing = @()
function Test-Tool($name, $hint) {
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) { $script:missing += "$name  ->  $hint" }
}
Test-Tool git      'winget install Git.Git'
Test-Tool gh       'winget install GitHub.cli ; then gh auth login'
Test-Tool python   'winget install Python.Python.3.14'
Test-Tool dotnet   'winget install Microsoft.DotNet.SDK.9'
Test-Tool csharp-ls 'dotnet tool install --global csharp-ls'
Test-Tool ffmpeg   'winget install Gyan.FFmpeg (only for gifs and the trailer)'
Test-Tool unity    'install the Unity CLI as the unity plugin''s unity-cli skill says'
if (Get-Command python -ErrorAction SilentlyContinue) {
    python -c "import PIL, numpy" 2>$null
    if ($LASTEXITCODE -ne 0) { $missing += 'Pillow/numpy  ->  python -m pip install pillow numpy' }
}
if ($missing.Count) {
    Write-Host "`nMissing:" -ForegroundColor Yellow
    $missing | ForEach-Object { Write-Host "  $_" }
} else {
    Write-Host "`nAll tools found."
}
Write-Host "`nPlugins are installed from Claude itself, see Docs/ClaudeKit/README.md."
