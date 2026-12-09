$ErrorActionPreference = 'Stop'
function Invoke-Spicetify {
    & spicetify @args
    if ($LASTEXITCODE -ne 0) { throw "Spicetify failed ($LASTEXITCODE)" }
}
if (Get-Process Spotify -ErrorAction SilentlyContinue) { throw 'Quit Spotify completely and rerun.' }
if (-not (Get-Command spicetify -ErrorAction SilentlyContinue)) {
    winget install --id Spicetify.Spicetify --exact
    if ($LASTEXITCODE -ne 0) { throw 'Installation failed.' }
    if (-not (Get-Command spicetify -ErrorAction SilentlyContinue)) {
        Write-Host 'Reopen PowerShell and run this script again.'
        exit 0
    }
}
$config = (& spicetify -c | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or -not $config) { throw 'Cannot locate Spicetify configuration.' }
$ext = Join-Path (Split-Path $config -Parent) 'Extensions'
New-Item -Path $ext -ItemType Directory -Force | Out-Null
Copy-Item (Join-Path $PSScriptRoot '../src/spotify-cdn-fix.js') (Join-Path $ext 'spotify-cdn-fix.js') -Force
Invoke-Spicetify config extensions spotify-cdn-fix.js
try { Invoke-Spicetify apply } catch { Invoke-Spicetify backup apply }
Write-Host 'Installed. Open Spotify.'
