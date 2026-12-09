# Shared Windows preflight. No changes to Store packages or ACLs.
function Initialize-CDNConsole {
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    $global:OutputEncoding = $utf8
    try { [Console]::OutputEncoding = $utf8 } catch { }
}

function Assert-CDNStandardUser {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Do not run as administrator or root'
    }
}

function Get-CDNSpotifyState {
    $store = @(Get-AppxPackage -Name SpotifyAB.SpotifyMusic -ErrorAction Stop).Count -gt 0
    $candidates = @(
        (Join-Path $env:APPDATA 'Spotify\Spotify.exe')
        (Join-Path $env:LOCALAPPDATA 'Spotify\Spotify.exe')
    )
    foreach ($key in @('HKCU:\Software\Microsoft\Windows\CurrentVersion\App Paths\Spotify.exe',
                       'HKLM:\Software\Microsoft\Windows\CurrentVersion\App Paths\Spotify.exe')) {
        if (Test-Path $key) { $candidates += (Get-Item $key).GetValue('') }
    }
    $desktop = $null
    foreach ($candidate in $candidates) {
        if ($candidate -and $candidate -notmatch '\\WindowsApps\\' -and
            (Test-Path -LiteralPath $candidate -PathType Leaf) -and
            (Test-Path -LiteralPath (Join-Path (Split-Path $candidate -Parent) 'Apps') -PathType Container)) {
            $desktop = $candidate
            break
        }
    }
    $prefs = Join-Path $env:APPDATA 'Spotify\prefs'
    $version = $null
    if ($desktop) { $version = (Get-Item -LiteralPath $desktop).VersionInfo.ProductVersion }
    $config = Join-Path $env:APPDATA 'spicetify\config-xpui.ini'
    $extension = Join-Path (Split-Path $config -Parent) 'Extensions\spotify-cdn-fix.js'
    $registered = $false
    if (Test-Path -LiteralPath $config -PathType Leaf) {
        $line = Get-Content -LiteralPath $config | Where-Object { $_ -match '^\s*extensions\s*=' } | Select-Object -First 1
        if ($line) {
            $registered = (($line -split '=',2)[1] -split '\|' | ForEach-Object { $_.Trim() }) -contains 'spotify-cdn-fix.js'
        }
    }
    $extVersion = $null
    if (Test-Path -LiteralPath $extension -PathType Leaf) {
        $match = Select-String -LiteralPath $extension -Pattern 'const VERSION = "([^"]+)"' | Select-Object -First 1
        if ($match) { $extVersion = $match.Matches[0].Groups[1].Value }
    }
    return [ordered]@{
        store = $store
        desktop = $desktop
        version = $version
        prefs = [bool](Test-Path -LiteralPath $prefs -PathType Leaf)
        prefsPath = $prefs
        running = [bool](Get-Process Spotify -ErrorAction SilentlyContinue)
        registered = $registered
        extensionVersion = $extVersion
    }
}

function Assert-CDNDesktop($state, [switch]$RequirePrefs) {
    if ($state.store) {
        throw 'Microsoft Store Spotify is installed. Remove the Store version manually and use the official desktop installer: https://www.spotify.com/download/windows/'
    }
    if (-not $state.desktop) {
        throw 'Spotify desktop installation not found. Install the standard Spotify client from spotify.com.'
    }
    if ($RequirePrefs -and -not $state.prefs) {
        throw 'Spotify preferences not found. Open Spotify, sign in, then retry.'
    }
}

function Stop-CDNSpotify([switch]$Allowed) {
    $processes = @(Get-Process Spotify -ErrorAction SilentlyContinue)
    if (-not $processes.Count) { return }
    if (-not $Allowed) { throw 'Quit Spotify completely and rerun.' }
    Write-Host '[1] Closing Spotify gracefully...'
    foreach ($process in $processes) {
        try { [void]$process.CloseMainWindow() } catch { }
    }
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 250
        if (-not (Get-Process Spotify -ErrorAction SilentlyContinue)) { return }
    }
    Write-Host '[1] Stopping remaining Spotify processes (user approved)...'
    Get-Process Spotify -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction Stop
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 250
        if (-not (Get-Process Spotify -ErrorAction SilentlyContinue)) { return }
    }
    throw 'Spotify is still running. No patch has been applied.'
}
