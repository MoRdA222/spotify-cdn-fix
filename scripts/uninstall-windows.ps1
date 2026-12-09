$ErrorActionPreference = 'Stop'
if (Get-Process Spotify -ErrorAction SilentlyContinue) { throw 'Quit Spotify completely first.' }
$config = (& spicetify -c | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or -not $config) { throw 'Cannot locate Spicetify configuration.' }
& spicetify config extensions spotify-cdn-fix.js-
if ($LASTEXITCODE -ne 0) { throw 'Cannot disable extension.' }
& spicetify apply
if ($LASTEXITCODE -ne 0) { throw 'Cannot apply configuration.' }
$file = Join-Path (Split-Path $config -Parent) 'Extensions/spotify-cdn-fix.js'
if (Test-Path $file) { Remove-Item -LiteralPath $file }
Write-Host 'CDN Fix removed; other extensions and Spicetify retained.'
