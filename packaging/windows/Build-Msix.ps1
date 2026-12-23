<#
.SYNOPSIS
Build an unsigned x64 MSIX from the Windows PyInstaller onedir distribution.
.DESCRIPTION
Build the input with python packaging/desktop/build.py --onedir --out dist/desktop-onedir.
Use the package identity and publisher values from Partner Center. AppDirectory
contains OfflineOSSAudit.exe and _internal. OutputPath is the complete .msix
filename outside that directory. MakeAppxPath is the Windows SDK MakeAppx.exe.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string] $AppDirectory,
    [Parameter(Mandatory = $true)][string] $AssetsPath,
    [Parameter(Mandatory = $true)][string] $IdentityName,
    [Parameter(Mandatory = $true)][string] $Publisher,
    [Parameter(Mandatory = $true)][string] $PublisherDisplayName,
    [ValidateNotNullOrEmpty()][string] $DisplayName,
    [ValidatePattern('^[0-9]+(\.[0-9]+){3}$')][string] $Version = '2.0.1.0',
    [Parameter(Mandatory = $true)][string] $MakeAppxPath,
    [Parameter(Mandatory = $true)][string] $OutputPath
)

$ErrorActionPreference = 'Stop'
$app = Get-Item -LiteralPath $AppDirectory
$makeAppx = (Get-Item -LiteralPath $MakeAppxPath).FullName
$assets = (Get-Item -LiteralPath $AssetsPath).FullName
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
if ([IO.Path]::GetExtension($output) -ine '.msix' -or [IO.Directory]::Exists($output)) {
    throw 'OutputPath must be an .msix file.'
}
if ($output.StartsWith($app.FullName.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'OutputPath must be outside AppDirectory.'
}
if (-not [IO.File]::Exists((Join-Path $app.FullName 'OfflineOSSAudit.exe')) -or
    -not [IO.Directory]::Exists((Join-Path $app.FullName '_internal'))) {
    throw 'AppDirectory must contain OfflineOSSAudit.exe and the _internal directory.'
}
foreach ($notice in 'LICENSE.txt','NOTICE.txt','LICENSE-endoflife.txt') {
    if (-not [IO.File]::Exists((Join-Path $app.FullName "_internal\$notice")) -and
        -not [IO.File]::Exists((Join-Path $app.FullName $notice))) {
        throw "Missing application notice: $notice"
    }
}

# Copy the entire frozen tree, including Qt helper executables and translations.
# Fail on links instead of following them to unrelated files outside the build.
function Copy-AppPayload([IO.DirectoryInfo] $Source, [string] $Destination) {
    [void][IO.Directory]::CreateDirectory($Destination)
    foreach ($entry in $Source.EnumerateFileSystemInfos()) {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Unsupported link in AppDirectory: $($entry.FullName)"
        }
        $target = [IO.Path]::Combine($Destination, $entry.Name)
        if ($entry -is [IO.DirectoryInfo]) {
            Copy-AppPayload $entry $target
        } else {
            [IO.File]::Copy($entry.FullName, $target)
        }
    }
}

# Assign XML values through the DOM so publisher names and display text are escaped.
$manifest = New-Object System.Xml.XmlDocument
$manifest.Load((Join-Path $PSScriptRoot 'AppxManifest.xml.in'))
if (-not $PSBoundParameters.ContainsKey('DisplayName')) {
    $DisplayName = $manifest.Package.Properties.DisplayName
}
$manifest.Package.Identity.SetAttribute('Name', $IdentityName)
$manifest.Package.Identity.SetAttribute('Publisher', $Publisher)
$manifest.Package.Identity.SetAttribute('Version', $Version)
$manifest.Package.Properties.DisplayName = $DisplayName
$manifest.Package.Properties.PublisherDisplayName = $PublisherDisplayName
$manifest.GetElementsByTagName('uap:VisualElements')[0].SetAttribute('DisplayName', $DisplayName)

# Stage only this release. Never package the working tree or an old output folder.
$parent = [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($output)).FullName
$work = Join-Path $parent ('msix-' + [guid]::NewGuid().ToString('N'))
$stage = Join-Path $work 'payload'
$package = Join-Path $work 'unsigned.msix'
[void](New-Item -ItemType Directory -Path $work)
try {
    Copy-AppPayload $app $stage
    $logoDir = [IO.Directory]::CreateDirectory((Join-Path $stage 'Assets')).FullName
    foreach ($logo in 'Square44x44Logo.png','Square150x150Logo.png','StoreLogo.png') {
        [IO.File]::Copy((Join-Path $assets $logo), (Join-Path $logoDir $logo))
    }
    $manifest.Save((Join-Path $stage 'AppxManifest.xml'))

    & $makeAppx pack /d $stage /p $package
    if ($LASTEXITCODE -ne 0 -or -not [IO.File]::Exists($package)) {
        throw "MakeAppx pack failed ($LASTEXITCODE)."
    }
    Move-Item -LiteralPath $package -Destination $output -Force
    Get-Item -LiteralPath $output
}
finally {
    $temp = Get-Item -LiteralPath $work
    if ($temp.FullName -eq $work -and $temp.Parent.FullName -eq $parent -and
        -not ($temp.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $temp.FullName -Recurse -Force
    }
}
