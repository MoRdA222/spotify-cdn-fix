param([switch]$CloseSpotify)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'windows-common.ps1')
Initialize-CDNConsole
Assert-CDNStandardUser
$state = Get-CDNSpotifyState
Assert-CDNDesktop $state -RequirePrefs
Stop-CDNSpotify -Allowed:$CloseSpotify
Write-Host '[2] Checking Spicetify...'
function Invoke-Spicetify {
    & spicetify @args
    if ($LASTEXITCODE -ne 0) { throw "Spicetify failed ($LASTEXITCODE)" }
}
if (-not (Get-Command spicetify -ErrorAction SilentlyContinue)) {
    winget install --id Spicetify.Spicetify --exact --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) { throw 'Installation failed.' }
    $env:Path += ';' + [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ';' + (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links') + ';' + (Join-Path $env:LOCALAPPDATA 'spicetify')
    if (-not (Get-Command spicetify -ErrorAction SilentlyContinue)) {
        throw 'Spicetify installed but not yet on PATH. Restart the installer and retry.'
    }
}
Write-Host '[3] Configuring Spotify paths and extension...'
Invoke-Spicetify config spotify_path (Split-Path $state.desktop -Parent)
Invoke-Spicetify config prefs_path $state.prefsPath
$config = (& spicetify -c | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or -not $config) { throw 'Cannot locate Spicetify configuration.' }
$ext = Join-Path (Split-Path $config -Parent) 'Extensions'
New-Item -Path $ext -ItemType Directory -Force | Out-Null
Copy-Item (Join-Path $PSScriptRoot '../src/spotify-cdn-fix.js') (Join-Path $ext 'spotify-cdn-fix.js') -Force
Invoke-Spicetify config extensions spotify-cdn-fix.js
$monitorDir = Join-Path $env:LOCALAPPDATA 'SpotifyCDNFix'
New-Item -ItemType Directory -Force -Path $monitorDir | Out-Null
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
$token = [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
[IO.File]::WriteAllText((Join-Path $monitorDir 'routing-monitor.token'), $token)
$monitor = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '../src/spotify-routing-monitor.js'))
[IO.File]::WriteAllText((Join-Path $ext 'spotify-routing-monitor.js'), $monitor.Replace('__ROUTING_MONITOR_TOKEN__', $token), [Text.UTF8Encoding]::new($false))
Invoke-Spicetify config extensions spotify-routing-monitor.js
Stop-CDNSpotify -Allowed:$CloseSpotify
Write-Host '[4] Applying Spotify patch...'
try { Invoke-Spicetify apply } catch { Invoke-Spicetify backup apply }
Write-Host 'Installed. Open Spotify.'
