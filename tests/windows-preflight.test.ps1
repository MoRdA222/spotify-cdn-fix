$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../scripts/windows-common.ps1')
function Assert-True($value, $message) { if (-not $value) { throw $message } }
function Assert-Throws([scriptblock]$block, [string]$fragment) {
    $caught = $false
    try { & $block } catch {
        $caught = $true
        if ($_.Exception.Message -notlike "*$fragment*") { throw }
    }
    if (-not $caught) { throw "Expected error: $fragment" }
}
Assert-Throws { Assert-CDNDesktop @{ store=$true; desktop=$null } } 'Microsoft Store'
Assert-Throws { Assert-CDNDesktop @{ store=$false; desktop=$null } } 'installation not found'
Assert-Throws { Assert-CDNDesktop @{ store=$false; desktop='C:\Spotify.exe'; prefs=$false } -RequirePrefs } 'preferences not found'
Assert-CDNDesktop @{ store=$false; desktop='C:\Spotify.exe'; prefs=$true } -RequirePrefs

# Mock process commands: this never touches actual processes on the runner.
$script:running = $true
$script:forced = $false
$script:graceful = $false
function Get-Process { param($Name, $ErrorAction) if ($script:running) {
    $p = [pscustomobject]@{Id=123}
    $p | Add-Member ScriptMethod CloseMainWindow {
        if ($script:graceful) { $script:running = $false }
        return $true
    }
    $p
} }
function Start-Sleep { param($Milliseconds) }
function Stop-Process {
    [CmdletBinding()]
    param([Parameter(ValueFromPipeline=$true)]$InputObject, [switch]$Force)
    process { $script:forced = $true; $script:running = $false }
}
Assert-Throws { Stop-CDNSpotify } 'Quit Spotify'
Assert-True ($script:running -and -not $script:forced) 'Process was touched without consent'
$script:graceful = $true
Stop-CDNSpotify -Allowed
Assert-True (-not $script:running -and -not $script:forced) 'Graceful close should not force'
$script:running = $true
$script:graceful = $false
Stop-CDNSpotify -Allowed
Assert-True (-not $script:running -and $script:forced) 'Approved fallback should stop remaining process'
Write-Host 'Windows preflight tests passed'
