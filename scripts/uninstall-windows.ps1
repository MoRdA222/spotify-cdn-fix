param([switch]$CloseSpotify)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'windows-common.ps1')
Initialize-CDNConsole
Assert-CDNStandardUser
$state = Get-CDNSpotifyState
Assert-CDNDesktop $state
if (-not (Get-Command spicetify -ErrorAction SilentlyContinue)) { Write-Host 'Spicetify not installed. Nothing to remove.'; exit 0 }
Stop-CDNSpotify -Allowed:$CloseSpotify
Write-Host '[2] Disabling CDN Fix...'
$config = (& spicetify -c | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or -not $config) { throw 'Cannot locate Spicetify configuration.' }
& spicetify config extensions spotify-cdn-fix.js-
if ($LASTEXITCODE -ne 0) { throw 'Cannot disable extension.' }
& spicetify config extensions spotify-routing-monitor.js-
if ($LASTEXITCODE -ne 0) { throw 'Cannot disable routing monitor.' }
Write-Host '[3] Applying configuration...'
& spicetify apply
if ($LASTEXITCODE -ne 0) { throw 'Cannot apply configuration.' }
$file = Join-Path (Split-Path $config -Parent) 'Extensions/spotify-cdn-fix.js'
if (Test-Path $file) { Remove-Item -LiteralPath $file }
$monitor = Join-Path (Split-Path $config -Parent) 'Extensions/spotify-routing-monitor.js'
if (Test-Path $monitor) { Remove-Item -LiteralPath $monitor }
$token = Join-Path $env:LOCALAPPDATA 'SpotifyCDNFix/routing-monitor.token'
if (Test-Path $token) { Remove-Item -LiteralPath $token }
Write-Host 'CDN Fix removed; other extensions and Spicetify retained.'
