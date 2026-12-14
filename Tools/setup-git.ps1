# One-time git setup for a clone of Uncrowned. Run from the repo root:
#   powershell -ExecutionPolicy Bypass -File Tools\setup-git.ps1
# Merge drivers live in .git/config, which git does not share, so every
# clone runs this once. Safe to run again.

$ErrorActionPreference = 'Stop'
$repo = (git rev-parse --show-toplevel).Trim()
Set-Location $repo

function Set-GitLocal([string]$key, [string]$value) {
    git config --local $key $value
    if ($LASTEXITCODE -ne 0) { throw "git config $key failed" }
}

# --- mergiraf: syntax-aware merge for .cs, .py, .json, .md ---
$mergiraf = (Get-Command mergiraf -ErrorAction SilentlyContinue).Source
if (-not $mergiraf) {
    $mergiraf = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter mergiraf.exe -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
}
if (-not $mergiraf) {
    Write-Host "Installing mergiraf with winget..."
    winget install --id Mergiraf.Mergiraf -e --accept-source-agreements --accept-package-agreements --silent
    $mergiraf = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter mergiraf.exe -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
}
if (-not $mergiraf) { throw "mergiraf not found and winget install failed" }
$mergirafSh = $mergiraf -replace '\\', '/'

Set-GitLocal merge.mergiraf.name 'mergiraf'
Set-GitLocal merge.mergiraf.driver "'$mergirafSh' merge --git %O %A %B -s %S -x %X -y %Y -p %P -l %L"

# --- UnityYAMLMerge: object-level merge for scenes, prefabs, assets ---
$version = ((Get-Content ProjectSettings\ProjectVersion.txt | Select-String 'm_EditorVersion:') -split ':\s*')[1].Trim()
$roots = @("$env:ProgramFiles\Unity\Hub\Editor")
$hubCfg = "$env:APPDATA\UnityHub\secondaryInstallPath.json"
if (Test-Path $hubCfg) {
    $second = (Get-Content $hubCfg -Raw).Trim().Trim('"')
    if ($second) { $roots += $second }
}
$yamlMerge = $null
foreach ($r in $roots) {
    $p = Join-Path $r "$version\Editor\Data\Tools\UnityYAMLMerge.exe"
    if (Test-Path $p) { $yamlMerge = $p; break }
}
if (-not $yamlMerge) {
    foreach ($r in $roots) {
        if (-not (Test-Path $r)) { continue }
        $any = Get-ChildItem $r -Directory | Sort-Object Name -Descending |
            ForEach-Object { Join-Path $_.FullName 'Editor\Data\Tools\UnityYAMLMerge.exe' } |
            Where-Object { Test-Path $_ } | Select-Object -First 1
        if ($any) { $yamlMerge = $any; Write-Warning "Unity $version not found, using $any"; break }
    }
}
if (-not $yamlMerge) { throw "UnityYAMLMerge.exe not found. Install Unity $version through Unity Hub." }
$yamlSh = $yamlMerge -replace '\\', '/'

Set-GitLocal merge.unityyamlmerge.name 'Unity SmartMerge'
Set-GitLocal merge.unityyamlmerge.driver "'$yamlSh' merge -h -p --force %O %B %A %A"
Set-GitLocal merge.unityyamlmerge.recursive 'binary'

# --- conflict display and memory ---
Set-GitLocal merge.conflictStyle 'zdiff3'   # markers also show the common base
Set-GitLocal rerere.enabled 'true'          # reuse a conflict resolution seen before
Set-GitLocal core.autocrlf 'true'

Write-Host "mergiraf:        $mergiraf"
Write-Host "UnityYAMLMerge:  $yamlMerge"
Write-Host "Done."
