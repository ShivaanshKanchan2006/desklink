param([string]$Distribution, [switch]$NoBuild)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'bridge-common.ps1')
$sourceIdentity = Get-BridgeIdentity (Join-Path $PSScriptRoot 'Package.appxmanifest')
$source = Get-BridgeSourceId $PSScriptRoot
$storage = Join-Path $env:LOCALAPPDATA 'DeskLink\NotificationBridge'
$work = Join-Path ([IO.Path]::GetTempPath()) ('DeskLink-bridge-' + [guid]::NewGuid().ToString('N'))
$destination = Join-Path $storage ("$($sourceIdentity.Version)-" + $source.Substring(0,16))
$repository = 'https://github.com/ShivaanshKanchan2006/desklink.git'

function Test-Distribution([string]$Path) {
    try {
        $meta = Get-Content -LiteralPath (Join-Path $Path 'bridge.json') -Raw | ConvertFrom-Json
        return ($meta.format -eq 1 -and $meta.architecture -eq 'x64' -and $meta.version -eq $sourceIdentity.Version -and
            $meta.source -ceq $source -and $meta.sha256 -ceq (Get-FileHash -LiteralPath (Join-Path $Path 'bridge.zip') -Algorithm SHA256).Hash.ToLowerInvariant())
    } catch { return $false }
}

function Install-Frameworks([string]$Path, [xml]$Manifest) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $available = @()
    if (Test-Path -LiteralPath $Path) {
        foreach ($file in (Get-ChildItem -LiteralPath $Path -File | Where-Object { $_.Extension -in '.appx','.msix' })) {
            $archive = [IO.Compression.ZipFile]::OpenRead($file.FullName)
            try {
                $entry = $archive.GetEntry('AppxManifest.xml')
                if (!$entry) { continue }
                $reader = New-Object IO.StreamReader($entry.Open())
                try { [xml]$manifestXml = $reader.ReadToEnd() } finally { $reader.Dispose() }
                $id = $manifestXml.Package.Identity
                if ($id.Publisher -notlike 'CN=Microsoft Corporation,*' -or $id.ProcessorArchitecture -notin 'x64','neutral') { continue }
                $available += [pscustomobject]@{ Identity=$id; File=$file.FullName }
            } finally { $archive.Dispose() }
        }
    }
    # Only install frameworks explicitly declared by the built app, and never downgrade.
    $required = @($Manifest.Package.Dependencies.PackageDependency | Where-Object { $_ })
    foreach ($dependency in ($required | Sort-Object @{Expression={ if ($_.Name -like 'Microsoft.VCLibs*') { 0 } else { 1 } }})) {
        if (Get-AppxPackage -Name $dependency.Name | Where-Object { $_.Publisher -eq $dependency.Publisher -and $_.Architecture -in 'X64','Neutral' -and [version]$_.Version -ge [version]$dependency.MinVersion }) { continue }
        $candidate = $available | Where-Object { $_.Identity.Name -eq $dependency.Name -and $_.Identity.Publisher -eq $dependency.Publisher -and [version]$_.Identity.Version -ge [version]$dependency.MinVersion } | Sort-Object @{Expression={[version]$_.Identity.Version}} -Descending | Select-Object -First 1
        if (!$candidate) { throw "Microsoft runtime dependency $($dependency.Name) is missing from the distribution." }
        # Windows validates the Microsoft package signature normally.
        Add-AppxPackage -Path $candidate.File -ErrorAction Stop
    }
}

try {
    if (![Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -notin 'AMD64','x86') { throw 'The prebuilt bridge supports x64 Windows only.' }
    $installed = Get-AppxPackage -Name $sourceIdentity.Name | Where-Object { $_.Publisher -eq $sourceIdentity.Publisher } | Sort-Object Version -Descending | Select-Object -First 1
    if ($installed -and [version]$installed.Version -gt [version]$sourceIdentity.Version) {
        Write-Host 'A newer notification bridge is already installed; leaving it unchanged.'
        exit 0
    }
    if ($installed -and $installed.InstallLocation -eq (Join-Path $destination 'app') -and [version]$installed.Version -eq [version]$sourceIdentity.Version) {
        Write-Host 'Notification bridge is already up to date.'
        exit 0
    }

    New-Item -ItemType Directory -Path $work | Out-Null
    if (!$Distribution) {
        $local = Join-Path $PSScriptRoot 'distribution'
        if (Test-Distribution $local) { $Distribution = $local }
        else {
            $download = Join-Path $work 'download'
            if (Get-Command git -ErrorAction SilentlyContinue) {
                Write-Host 'Downloading the prebuilt bridge from the private DeskLink repository (Git sign-in may be requested)...'
                & git clone --quiet --depth 1 --single-branch --branch bridge-dist $repository $download
                if ($LASTEXITCODE -eq 0 -and (Test-Distribution $download)) { $Distribution = $download }
            }
            if (!$Distribution -and !$NoBuild) {
                # Only use tools already present; never install Visual Studio or the SDK.
                $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
                if (Test-Path -LiteralPath $vswhere) {
                    Write-Host 'Matching prebuilt bridge unavailable; trying existing command-line build tools.'
                    $Distribution = Join-Path $work 'built'
                    & (Join-Path $PSScriptRoot 'build-bridge.ps1') -Output $Distribution
                }
            }
        }
    }
    if (!$Distribution -or !(Test-Distribution $Distribution)) {
        throw 'No matching bridge build. Wait for the GitHub Actions bridge build, or download bridge.zip and bridge.json from branch bridge-dist into notification-bridge\distribution, then rerun setup.'
    }
    # Windows requires Developer Mode for unsigned loose-app registration.
    # Never alter policy, install a certificate, or request elevation automatically.
    $dev = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock' -Name AllowDevelopmentWithoutDevLicense -ErrorAction SilentlyContinue
    if (!$dev -or $dev.AllowDevelopmentWithoutDevLicense -ne 1) {
        throw 'Developer Mode is required for this unsigned private development package. Enable it yourself in Windows Settings if you trust the source, then rerun setup.'
    }
    $stage = Join-Path $work 'stage'
    Expand-Archive -LiteralPath (Join-Path $Distribution 'bridge.zip') -DestinationPath $stage
    $manifest = Join-Path $stage 'app\AppxManifest.xml'
    $id = Get-BridgeIdentity $manifest
    if ($id.Name -ne $sourceIdentity.Name -or $id.Publisher -ne $sourceIdentity.Publisher -or $id.Version -ne $sourceIdentity.Version -or $id.ProcessorArchitecture -ne 'x64') { throw 'Unexpected bridge package identity.' }
    [xml]$xml = Get-Content -LiteralPath $manifest -Raw
    Install-Frameworks (Join-Path $stage 'dependencies') $xml
    New-Item -ItemType Directory -Path $storage -Force | Out-Null
    # Keep the loose app in a stable per-version directory: do not register from TEMP.
    if (Test-Path -LiteralPath $destination) {
        if ($installed -and $installed.InstallLocation -eq (Join-Path $destination 'app')) { throw 'Existing installed bridge is using this directory. Close it and retry.' }
        Remove-Item -LiteralPath $destination -Recurse -Force
    }
    Move-Item -LiteralPath $stage -Destination $destination
    Add-AppxPackage -Register (Join-Path $destination 'app\AppxManifest.xml') -ForceApplicationShutdown -ErrorAction Stop
    $result = Get-AppxPackage -Name $sourceIdentity.Name | Where-Object { $_.Publisher -eq $sourceIdentity.Publisher -and $_.InstallLocation -eq (Join-Path $destination 'app') -and [version]$_.Version -eq [version]$sourceIdentity.Version }
    if (!$result) { throw 'Windows did not confirm the bridge registration.' }
    Write-Host 'Notification bridge installed. Open it from the Start menu once to grant Windows notification access if needed.'
    # Launch the settings window only for initial setup or if user consent is not known.
    $snapshot = Join-Path $env:LOCALAPPDATA ("Packages\" + $result.PackageFamilyName + "\LocalState\notifications.json")
    $allowed = $false
    try { $allowed = (Get-Content -LiteralPath $snapshot -Raw | ConvertFrom-Json).state -eq 'allowed' } catch {}
    if (!$allowed) {
        try { Start-Process explorer.exe ("shell:AppsFolder\" + $result.PackageFamilyName + '!App') } catch { Write-Warning "Open DeskLink Notification Bridge from Start to grant access." }
    }
    exit 0
} catch {
    Write-Warning ("Notification bridge setup: " + $_.Exception.Message)
    exit 1
} finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
