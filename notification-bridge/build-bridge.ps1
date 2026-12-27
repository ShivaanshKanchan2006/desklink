param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'bridge-common.ps1')
$root = $PSScriptRoot
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (!(Test-Path -LiteralPath $vswhere)) { throw 'MSBuild UWP tooling is not installed. Use the prebuilt GitHub distribution.' }
$msbuild = & $vswhere -latest -products '*' -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | Select-Object -First 1
if (!$msbuild) { throw 'MSBuild not found.' }
$makeappx = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe'
if (!(Test-Path -LiteralPath $makeappx)) { throw 'Windows SDK 10.0.26100.0 packaging tools are missing.' }
$work = Join-Path ([IO.Path]::GetTempPath()) ('DeskLink-build-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
try {
    $packages = Join-Path $work 'packages'
    $layout = Join-Path $work 'layout'
    New-Item -ItemType Directory -Path $layout | Out-Null
    & $msbuild (Join-Path $root 'DeskLink.NotificationBridge.csproj') /restore /m /p:Configuration=Release /p:Platform=x64 /p:AppxBundle=Never /p:UapAppxPackageBuildMode=SideloadOnly /p:AppxPackageSigningEnabled=false /p:GenerateAppxPackageOnBuild=true "/p:AppxPackageDir=$packages/"
    if ($LASTEXITCODE -ne 0) { throw "Bridge build failed (MSBuild exit $LASTEXITCODE)." }
    $app = @(Get-ChildItem -LiteralPath $packages -Recurse -File | Where-Object { $_.Extension -in '.appx','.msix' -and $_.Name -like 'DeskLink.NotificationBridge_*' })
    if ($app.Count -ne 1) { throw "Expected one x64 bridge package, found $($app.Count)." }
    $appDir = Join-Path $layout 'app'
    & $makeappx unpack /p $app[0].FullName /d $appDir /o
    if ($LASTEXITCODE -ne 0) { throw 'Could not unpack built bridge.' }
    $identity = Get-BridgeIdentity (Join-Path $appDir 'AppxManifest.xml')
    $sourceIdentity = Get-BridgeIdentity (Join-Path $root 'Package.appxmanifest')
    if ($identity.Name -ne $sourceIdentity.Name -or $identity.Publisher -ne $sourceIdentity.Publisher -or $identity.Version -ne $sourceIdentity.Version -or $identity.ProcessorArchitecture -ne 'x64') {
        throw 'Built package identity or architecture does not match the project.'
    }
    # Development registration uses the unpacked application files, not the package footprint.
    foreach ($name in @('AppxBlockMap.xml','AppxSignature.p7x','[Content_Types].xml')) {
        Remove-Item -LiteralPath (Join-Path $appDir $name) -Force -ErrorAction SilentlyContinue
    }
    $deps = Join-Path $layout 'dependencies'
    New-Item -ItemType Directory -Path $deps | Out-Null
    # MSBuild includes Microsoft-signed runtime framework packages in Dependencies/x64.
    Get-ChildItem -LiteralPath $packages -Recurse -File | Where-Object {
        $_.Extension -in '.appx','.msix' -and $_.FullName -match '[\\/]Dependencies[\\/]' -and
        $_.FullName -notmatch '[\\/]Dependencies[\\/](x86|arm|arm64)[\\/]'
    } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $deps -Force }
    New-Item -ItemType Directory -Path $Output -Force | Out-Null
    $zip = Join-Path $Output 'bridge.zip'
    Compress-Archive -Path (Join-Path $layout '*') -DestinationPath $zip -Force
    [ordered]@{
        format = 1
        architecture = 'x64'
        version = [string]$identity.Version
        source = Get-BridgeSourceId $root
        sha256 = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Output 'bridge.json') -Encoding UTF8
    Write-Host "Bridge distribution built: $Output"
} finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
