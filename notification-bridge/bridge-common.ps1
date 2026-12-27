# Shared deterministic fingerprint for the compiled bridge source.
function Get-BridgeSourceId {
    param([string]$Root)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $files = @('App.xaml', 'App.xaml.cs', 'DeskLink.NotificationBridge.csproj', 'Package.appxmanifest', 'build-bridge.ps1', 'bridge-common.ps1')
        $files += @(Get-ChildItem -LiteralPath (Join-Path $Root 'Assets') -File | ForEach-Object { 'Assets/' + $_.Name })
        $records = foreach ($name in ($files | Sort-Object)) {
            $path = Join-Path $Root $name
            if ($name -like 'Assets/*') {
                $bytes = [IO.File]::ReadAllBytes($path)
            } else {
                $bytes = [Text.Encoding]::UTF8.GetBytes(([IO.File]::ReadAllText($path) -replace "`r`n", "`n"))
            }
            $hash = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant()
            "$name=$hash"
        }
        [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($records -join "`n")))).Replace('-', '').ToLowerInvariant()
    } finally { $sha.Dispose() }
}

function Get-BridgeIdentity {
    param([string]$Manifest)
    [xml]$xml = Get-Content -LiteralPath $Manifest -Raw
    $xml.Package.Identity
}
