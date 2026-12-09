$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'windows-common.ps1')
Initialize-CDNConsole
Get-CDNSpotifyState | ConvertTo-Json -Compress
