<#
.SYNOPSIS
Installs the kit's sandbox Rust toolchain recipe (rust-<version>.json) and
companion crates.io mirror profile outside the kit (README.md, Operators:
Windows (Podman Machine)).

.DESCRIPTION
Nothing is built: the recipe pins four official static.rust-lang.org archives
by SHA-256, and --hull-toolchain add downloads, verifies, and extracts
them on demand. The script copies the architecture-matched rust recipe and the
crates.io mirror profile to the output directory; it needs neither podman.exe
nor a running Podman machine. The sandbox reaches Windows files through drive
letters only (C:\ is /mnt/c), so the kit and output directory must be on a
local drive letter. The script never changes the sandbox toolchain or mirror
libraries: it prints separate commands to register rust and optionally the
crates.io mirror profile.

.PARAMETER Arch
Target Linux architecture: x86_64 or aarch64 (default: host architecture;
amd64/x64 and arm64 are normalized).

.PARAMETER RecipeDir
Where to write the recipe and mirror profile
(default: %LOCALAPPDATA%\rust-toolchain).

.PARAMETER MirrorName
Name of the installed mirror profile (default: crates-io).

.PARAMETER MirrorDefault
Set "default": true on the installed mirror profile (default: false).

.PARAMETER NoRegisterHint
Omit installed paths and registration commands from the output.
#>
[CmdletBinding()]
param(
    [string]$Arch = '',
    [string]$RecipeDir = '',
    [AllowEmptyString()][string]$MirrorName = 'crates-io',
    [switch]$MirrorDefault,
    [switch]$NoRegisterHint
)

Set-StrictMode -Version 3
$ErrorActionPreference = 'Stop'

$Tool = 'rust'
$DefaultMirrorName = 'crates-io'
$MaxProfileBytes = 65536
$Wrappers = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Exit-Build([string]$Message) {
    [Console]::Error.WriteLine('build.ps1: ' + $Message)
    exit 1
}

function Get-FullPath([string]$Path) {
    return [IO.Path]::GetFullPath($Path).TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
}

function Test-Inside([string]$Path, [string]$Directory) {
    $comparison = [StringComparison]::OrdinalIgnoreCase
    if ([IO.Path]::DirectorySeparatorChar -eq '/') { $comparison = [StringComparison]::Ordinal }
    if ([string]::Equals($Path, $Directory, $comparison)) { return $true }
    foreach ($separator in @([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)) {
        if ($Path.StartsWith($Directory + $separator, $comparison)) { return $true }
    }
    return $false
}

function Test-SandboxPath([string]$Path) {
    # Whether the sandbox's Windows entry can translate the full path: a drive
    # letter (C:\Kits is /mnt/c/Kits), or an absolute POSIX path, as PowerShell
    # 7 gives on Linux. \\server\share and \\?\C:\ are not translated.
    return ($Path -match '^[A-Za-z]:(?:[\\/]|\z)') -or ($Path -match '^/(?!/)')
}

function Get-RecipeField($Recipe, [string]$Field) {
    if ($Recipe -isnot [Management.Automation.PSCustomObject]) { return $null }
    $property = $Recipe.PSObject.Properties[$Field]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function Resolve-Architecture([string]$Requested) {
    $raw = $Requested
    if (-not $raw) {
        try {
            $raw = [string][Runtime.InteropServices.RuntimeInformation]::OSArchitecture
        } catch {
            $raw = ''
        }
        if (-not $raw) {
            if ($env:PROCESSOR_ARCHITEW6432) {
                $raw = $env:PROCESSOR_ARCHITEW6432
            } elseif ($env:PROCESSOR_ARCHITECTURE) {
                $raw = $env:PROCESSOR_ARCHITECTURE
            }
        }
    }
    switch ($raw.ToLowerInvariant()) {
        'x86_64' { return 'x86_64' }
        'amd64' { return 'x86_64' }
        'x64' { return 'x86_64' }
        'aarch64' { return 'aarch64' }
        'arm64' { return 'aarch64' }
        default { return '' }
    }
}

function ConvertTo-JsonString([string]$Value) {
    return '"' + $Value.Replace('\', '\\').Replace('"', '\"') + '"'
}

function Format-MirrorProfileJson(
    [string]$ProfileName,
    [string]$Revision,
    [bool]$IsDefault,
    [string]$UpstreamId,
    [string]$BaseUrl,
    [string[]]$ArtifactBaseUrls
) {
    $artifacts = @($ArtifactBaseUrls)
    $lines = New-Object System.Collections.Generic.List[string]
    [void]$lines.Add('{')
    [void]$lines.Add('  "schema": 1,')
    [void]$lines.Add('  "name": ' + (ConvertTo-JsonString $ProfileName) + ',')
    [void]$lines.Add('  "revision": ' + (ConvertTo-JsonString $Revision) + ',')
    [void]$lines.Add('  "default": ' + $(if ($IsDefault) { 'true' } else { 'false' }) + ',')
    [void]$lines.Add('  "upstreams": [')
    [void]$lines.Add('    {')
    [void]$lines.Add('      "id": ' + (ConvertTo-JsonString $UpstreamId) + ',')
    [void]$lines.Add('      "ecosystem": "cargo",')
    if ($artifacts.Count -gt 0) {
        [void]$lines.Add('      "base_url": ' + (ConvertTo-JsonString $BaseUrl) + ',')
        [void]$lines.Add('      "artifact_bases": [')
        for ($i = 0; $i -lt $artifacts.Count; $i++) {
            [void]$lines.Add('        {')
            [void]$lines.Add('          "base_url": ' + (ConvertTo-JsonString $artifacts[$i]))
            if ($i -lt ($artifacts.Count - 1)) {
                [void]$lines.Add('        },')
            } else {
                [void]$lines.Add('        }')
            }
        }
        [void]$lines.Add('      ]')
    } else {
        [void]$lines.Add('      "base_url": ' + (ConvertTo-JsonString $BaseUrl))
    }
    [void]$lines.Add('    }')
    [void]$lines.Add('  ]')
    [void]$lines.Add('}')
    return ($lines -join "`n") + "`n"
}

function Write-AtomicFile([string]$Directory, [string]$FileName, [byte[]]$Bytes, [switch]$ReadOnly) {
    $target = Join-Path $Directory $FileName
    $staged = Join-Path $Directory ('.' + $FileName + '.' + [Guid]::NewGuid().ToString('N') + '.tmp')
    # On Windows a recipe is published with the read-only attribute: the sandbox
    # sees DrvFS files without it as group- and world-writable and refuses them.
    $protect = $ReadOnly.IsPresent -and ([IO.Path]::DirectorySeparatorChar -eq '\')
    $clearedReadOnly = $false
    try {
        [void][IO.Directory]::CreateDirectory($Directory)
        [IO.File]::WriteAllBytes($staged, $Bytes)
        if ([IO.File]::Exists($target)) {
            if ($protect -and (([IO.File]::GetAttributes($target) -band [IO.FileAttributes]::ReadOnly) -ne 0)) {
                # File.Replace cannot overwrite a read-only destination; clear it only
                # for the publication step and restore it below if replacement fails.
                [IO.File]::SetAttributes($target,
                    [IO.FileAttributes]([IO.File]::GetAttributes($target) -band (-bnot [IO.FileAttributes]::ReadOnly)))
                $clearedReadOnly = $true
            }
            # [NullString]::Value: a plain $null would reach .NET as an empty backup path.
            [IO.File]::Replace($staged, $target, [NullString]::Value)
        } else {
            [IO.File]::Move($staged, $target)
        }
        if ($protect) {
            [IO.File]::SetAttributes($target,
                [IO.FileAttributes]([IO.File]::GetAttributes($target) -bor [IO.FileAttributes]::ReadOnly))
        }
    } catch {
        $reason = $_.Exception.Message
        if ($clearedReadOnly -and [IO.File]::Exists($target)) {
            try {
                [IO.File]::SetAttributes($target,
                    [IO.FileAttributes]([IO.File]::GetAttributes($target) -bor [IO.FileAttributes]::ReadOnly))
            } catch {
                $reason += '; could not restore the read-only attribute on ' + $target + ': ' + $_.Exception.Message
            }
        }
        Remove-Item -LiteralPath $staged -Force -ErrorAction SilentlyContinue
        Exit-Build ('cannot write ' + $target + ': ' + $reason)
    }
    return $target
}

$kit = Get-FullPath $PSScriptRoot
if (-not (Test-SandboxPath $kit)) {
    Exit-Build ('the kit ' + $kit + ' is not on a drive letter; the sandbox reaches Windows files only through ' +
        'drive letters, so copy the kit to a local drive')
}

# Validate recipe directory before creating or writing anything.
if (-not $RecipeDir) {
    if (-not $env:LOCALAPPDATA) { Exit-Build 'LOCALAPPDATA is not set; pass -RecipeDir' }
    $RecipeDir = Join-Path $env:LOCALAPPDATA 'rust-toolchain'
}
try {
    $RecipeDir = Get-FullPath ($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($RecipeDir))
} catch {
    Exit-Build ('cannot use the recipe directory ' + $RecipeDir + ': ' + $_.Exception.Message +
        '; choose a directory on a local drive (-RecipeDir)')
}
if (Test-Inside $RecipeDir $kit) {
    Exit-Build ('the recipe directory ' + $RecipeDir + ' is inside the kit; the sandbox refuses recipes inside a ' +
        "session's writable mounts, so choose a directory outside it (-RecipeDir)")
}
if (-not (Test-SandboxPath $RecipeDir)) {
    Exit-Build ('the recipe directory ' + $RecipeDir + ' is not on a drive letter; the sandbox reaches Windows ' +
        'files only through drive letters, so choose a directory on a local drive (-RecipeDir)')
}

# Find architectures that have reviewed Rust recipes.
$recipesDir = Join-Path $kit 'recipes'
if (-not (Test-Path -LiteralPath $recipesDir -PathType Container)) {
    Exit-Build ('no reviewed recipes directory found under ' + $recipesDir)
}
$availableArches = @(
    Get-ChildItem -LiteralPath $recipesDir -Filter ($Tool + '.*.json') -File |
    ForEach-Object { $_.Name.Substring($Tool.Length + 1, $_.Name.Length - $Tool.Length - 6) } |
    Sort-Object -Unique
)
if ($availableArches.Count -eq 0) {
    Exit-Build ('no reviewed Rust recipe found under ' + $recipesDir)
}

$selectedArch = Resolve-Architecture $Arch
if (-not $selectedArch) {
    Exit-Build ("unsupported architecture '" + $Arch + "'; use one of: " + ($availableArches -join ', '))
}
if ($availableArches -notcontains $selectedArch) {
    Exit-Build ('no reviewed Rust recipe for architecture ' + $selectedArch + '; available: ' +
        ($availableArches -join ', ') + ' (see README.md)')
}

# Load and validate the recipe before touching the filesystem.
$sourceRecipe = Join-Path $recipesDir ($Tool + '.' + $selectedArch + '.json')
try {
    $recipeBytes = [IO.File]::ReadAllBytes($sourceRecipe)
    $parsedRecipe = $Utf8NoBom.GetString($recipeBytes) | ConvertFrom-Json
} catch {
    Exit-Build ('cannot read ' + $sourceRecipe + ': ' + $_.Exception.Message)
}
$recipeName = Get-RecipeField $parsedRecipe 'name'
if (-not (($recipeName -is [string]) -and ($recipeName -ceq $Tool))) {
    Exit-Build ($sourceRecipe + ' does not name the toolchain ' + $Tool)
}
$recipeVersion = Get-RecipeField $parsedRecipe 'version'
if (-not (($recipeVersion -is [string]) -and ($recipeVersion -cmatch '^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}\z'))) {
    Exit-Build ($sourceRecipe + ' has no usable version: ' + [string]$recipeVersion)
}
$recipeFileName = $Tool + '-' + $recipeVersion + '.json'

# Validate mirror name and load crates.io profile before touching the filesystem.
if (-not $MirrorName -or ($MirrorName -cnotmatch '^[a-z0-9][a-z0-9._-]{0,63}\z')) {
    Exit-Build ("invalid -MirrorName '" + $MirrorName + "': must match [a-z0-9][a-z0-9._-]{0,63}")
}

$sourceMirror = Join-Path (Join-Path $kit 'mirrors') ($DefaultMirrorName + '.json')
if (-not (Test-Path -LiteralPath $sourceMirror -PathType Leaf)) {
    Exit-Build ('cannot read the kit''s mirror profile ' + $sourceMirror)
}
try {
    $mirrorRawBytes = [IO.File]::ReadAllBytes($sourceMirror)
    $parsedMirror = $Utf8NoBom.GetString($mirrorRawBytes) | ConvertFrom-Json
} catch {
    Exit-Build ('cannot read ' + $sourceMirror + ': ' + $_.Exception.Message)
}
$sourceMirrorName = Get-RecipeField $parsedMirror 'name'
if (-not (($sourceMirrorName -is [string]) -and ($sourceMirrorName -ceq $DefaultMirrorName))) {
    Exit-Build ($sourceMirror + ' does not name the mirror profile ' + $DefaultMirrorName)
}
$mirrorRevision = Get-RecipeField $parsedMirror 'revision'
if (-not (($mirrorRevision -is [string]) -and ($mirrorRevision -cmatch '^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}\z'))) {
    Exit-Build ($sourceMirror + ' has no usable revision: ' + [string]$mirrorRevision)
}
$upstreams = @(Get-RecipeField $parsedMirror 'upstreams')
if ($upstreams.Count -lt 1 -or $null -eq $upstreams[0]) {
    Exit-Build ($sourceMirror + ' defines no upstream')
}
$upstreamId = Get-RecipeField $upstreams[0] 'id'
$upstreamBaseUrl = Get-RecipeField $upstreams[0] 'base_url'
if (-not (($upstreamId -is [string]) -and $upstreamId) -or -not (($upstreamBaseUrl -is [string]) -and $upstreamBaseUrl)) {
    Exit-Build ($sourceMirror + ' has an invalid upstream definition')
}

$artifactBaseList = New-Object System.Collections.Generic.List[string]
$rawArtifacts = Get-RecipeField $upstreams[0] 'artifact_bases'
if ($null -ne $rawArtifacts) {
    foreach ($entry in @($rawArtifacts)) {
        $entryUrl = Get-RecipeField $entry 'base_url'
        if (-not (($entryUrl -is [string]) -and $entryUrl)) {
            Exit-Build ($sourceMirror + ' has an invalid artifact_bases entry')
        }
        [void]$artifactBaseList.Add($entryUrl)
    }
}
[string[]]$artifactBaseUrls = $artifactBaseList.ToArray()

if (($MirrorName -ceq $DefaultMirrorName) -and (-not $MirrorDefault.IsPresent)) {
    $mirrorBytes = $mirrorRawBytes
} else {
    $mirrorJson = Format-MirrorProfileJson $MirrorName $mirrorRevision $MirrorDefault.IsPresent $upstreamId $upstreamBaseUrl $artifactBaseUrls
    $mirrorBytes = $Utf8NoBom.GetBytes($mirrorJson)
}
if ($mirrorBytes.Length -gt $MaxProfileBytes) {
    Exit-Build 'mirror profile exceeds the 64 KiB sandbox limit'
}
$mirrorFileName = $MirrorName + '-mirror-' + $mirrorRevision + '.json'

# Compute registration directory before writing.
$recipePreview = Join-Path $RecipeDir $recipeFileName
$registerDir = $kit
$kitParent = [IO.Path]::GetDirectoryName($kit)
if ($kitParent) { $kitParent = Get-FullPath $kitParent }
if (-not $kitParent -or (Test-Inside $recipePreview $kitParent)) {
    $registerDir = Join-Path $kit 'tests'
    if (-not (Test-Path -LiteralPath $registerDir -PathType Container)) {
        Exit-Build ('the kit has no tests directory (' + $registerDir + '); move the kit into a subdirectory such as C:\Kits\ and run the build again')
    }
}

$installedRecipe = Write-AtomicFile $RecipeDir $recipeFileName $recipeBytes -ReadOnly
$mirrorProfile = Write-AtomicFile $RecipeDir $mirrorFileName $mirrorBytes

Write-Output ''
Write-Output ('Installed the Rust recipe (' + $Tool + ' ' + $recipeVersion + '; ' + $selectedArch + '; nothing to build: archives are pinned by SHA-256)')
Write-Output ('and the ' + $MirrorName + ' crates.io mirror profile.')

if (-not $NoRegisterHint.IsPresent) {
    $quotedDir = $registerDir.Replace("'", "''")
    Write-Output ('Recipe (' + $Tool + '): ' + $installedRecipe)
    Write-Output ('Mirror profile: ' + $mirrorProfile)
    Write-Output ''
    Write-Output ('Register the toolchain from PowerShell with any sandbox wrapper (' + $Wrappers + '), for example:')
    Write-Output ''
    Write-Output ("  Set-Location -LiteralPath '" + $quotedDir + "'")
    Write-Output ("  hull-core --hull-toolchain add '" + $installedRecipe.Replace("'", "''") + "'")
    Write-Output ''
    Write-Output 'Optionally register and verify the crates.io mirror profile (for mirror or provider mode):'
    Write-Output ''
    Write-Output ("  Set-Location -LiteralPath '" + $quotedDir + "'")
    Write-Output ("  hull-core --hull-mirror add '" + $mirrorProfile.Replace("'", "''") + "'")
    Write-Output ("  hull-core --hull-mirror verify '" + $MirrorName.Replace("'", "''") + "'")
    Write-Output ''
    Write-Output 'Run registration commands as printed, not from your home directory: the wrappers refuse files inside the directory they run from.'
}
