# Read-only, one-shot Windows media metadata; no persistent PowerShell process.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$managerType = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType=WindowsRuntime]
$propertiesType = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties, Windows.Media.Control, ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 } | Select-Object -First 1
function Await($operation, $type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($operation))
    if (-not $task.Wait(1500)) { throw 'Media session timed out' }
    return $task.Result
}
$manager = Await ($managerType::RequestAsync()) $managerType
$session = $manager.GetCurrentSession()
if ($null -eq $session) { @{available=$false} | ConvertTo-Json -Compress; exit }
$properties = Await ($session.TryGetMediaPropertiesAsync()) $propertiesType
$info = $session.GetPlaybackInfo()
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
@{available=$true;title=[string]$properties.Title;artist=[string]$properties.Artist;state=[string]$info.PlaybackStatus} | ConvertTo-Json -Compress
