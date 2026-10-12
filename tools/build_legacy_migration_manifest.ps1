param(
    [Parameter(Mandatory = $true)]
    [string] $ArchiveRoot,

    [string] $RepositoryRoot
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $RepositoryRoot) {
    $RepositoryRoot = Split-Path -Parent $PSScriptRoot
}

function Get-PortablePath([string] $Path) {
    return $Path.Replace('\', '/')
}

function Get-Hash([string] $Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function New-MigrationItem(
    [string] $Kind,
    [string] $SourceRelative,
    [string] $DestinationRelative,
    [string] $Transform
) {
    $source = Join-Path $ArchiveRoot $SourceRelative
    $destination = Join-Path $RepositoryRoot $DestinationRelative
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Missing migration source: $source"
    }
    if (-not (Test-Path -LiteralPath $destination -PathType Leaf)) {
        throw "Missing migration destination: $destination"
    }

    $sourceInfo = Get-Item -LiteralPath $source
    $destinationInfo = Get-Item -LiteralPath $destination
    return [ordered]@{
        platform = 'xbox360-2013'
        kind = $Kind
        source = Get-PortablePath $SourceRelative
        sourceBytes = $sourceInfo.Length
        sourceSha256 = Get-Hash $source
        destination = Get-PortablePath $DestinationRelative
        destinationBytes = $destinationInfo.Length
        destinationSha256 = Get-Hash $destination
        transform = $Transform
    }
}

function New-ExternalItem([string] $Kind, [string] $SourceRelative) {
    $source = Join-Path $ArchiveRoot $SourceRelative
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Missing external source: $source"
    }
    $sourceInfo = Get-Item -LiteralPath $source
    return [ordered]@{
        platform = 'xbox360-2013'
        kind = $Kind
        source = Get-PortablePath $SourceRelative
        bytes = $sourceInfo.Length
        sha256 = Get-Hash $source
        externalOnly = $true
    }
}

$items = [System.Collections.Generic.List[object]]::new()
$items.Add((New-MigrationItem `
    'legacy-database' `
    '01_KNOWLEDGE_DATABASES\GOWJ_Xbox360_2013\GOWJ_Xbox360_2013_FOLDED_DATABASE.md' `
    'research\legacy-imports\xbox360-2013\folded-database.md' `
    'none'))

$items.Add((New-MigrationItem `
    'legacy-tool' `
    '02_ACTIVE_TOOLS\GOWJ_Xbox360_2013\Source_Tree_Reconstruct_Tool_2026_06\gowj_source_tree_txt_reconstruct.js' `
    'research\legacy-tools\xbox360-2013\source-tree-reconstruct\gowj_source_tree_txt_reconstruct.js' `
    'none'))

$textureRoot = '02_ACTIVE_TOOLS\GOWJ_TARGETED_TEXTURE_EXTRACTOR'
$textureFiles = @(
    'gowj_targeted_asset_dump.py',
    'LICENSE_libmspack_LGPL-2.1.txt',
    'MP_Skyline_PACKAGE_PROOF.json',
    'MP_Skyline_TEXTURE_MIP_MANIFEST.json',
    'NATIVE_DECODER_BUILD_NOTES.txt',
    'PROVEN_TEST_RESULTS.json',
    'README_FIRST.txt',
    'requirements.txt',
    'RUN_GOWJ_TARGETED_ASSET_DUMP.bat',
    'RUN_MANIFEST_ONLY.bat',
    'VERSION.json',
    'native_source\lzx.h',
    'native_source\lzxd.c',
    'native_source\readbits.h',
    'native_source\readhuff.h',
    'native_source\system.h',
    'native_source\wrapper.c'
)
foreach ($relative in $textureFiles) {
    $items.Add((New-MigrationItem `
        'legacy-texture-tool' `
        "$textureRoot\$relative" `
        "research\legacy-tools\xbox360-2013\targeted-texture-extractor\$relative" `
        'none'))
}

$jackSourceRoot = '03_REPORTS_AND_PROOFS\GOWJ_Xbox360_2013\GOWJ_2012_04_23_Jack_Initial_Crack_2026_08_15'
$jackSource = Join-Path $ArchiveRoot $jackSourceRoot
$reportTransform = 'replace machine-specific roots with ${GOWJ_JACK_ORIGINAL_ROOT}, ${GOWJ_JACK_BUILD_ROOT}, ${GOWJ_JACK_REPORT_ROOT}, ${GOWJ_X360_ROOT}, and ${GOWJ_X360_DLC_ROOT}'
Get-ChildItem -LiteralPath $jackSource -File |
    Where-Object { $_.Extension.ToLowerInvariant() -in '.csv', '.json', '.md' } |
    Sort-Object Name |
    ForEach-Object {
        $items.Add((New-MigrationItem `
            'legacy-report' `
            "$jackSourceRoot\$($_.Name)" `
            "evidence\legacy-reports\xbox360-2013\jack-build\$($_.Name)" `
            $reportTransform))
    }

$external = [System.Collections.Generic.List[object]]::new()
$external.Add((New-ExternalItem 'native-decoder-binary' "$textureRoot\GOWJ_LZX_X64.dll"))
$external.Add((New-ExternalItem 'python-cache' "$textureRoot\__pycache__\gowj_targeted_asset_dump.cpython-311.pyc"))
$external.Add((New-ExternalItem 'python-cache' "$textureRoot\__pycache__\gowj_targeted_asset_dump.cpython-312.pyc"))
$external.Add((New-ExternalItem 'expanded-umodel-list' "$jackSourceRoot\umodel_list_MP_Centennial.txt"))
$external.Add((New-ExternalItem 'expanded-umodel-list' "$jackSourceRoot\umodel_list_MP_NickTown.txt"))
$external.Add((New-ExternalItem `
    'generated-proof-archive' `
    '03_REPORTS_AND_PROOFS\GOWJ_Xbox360_2013\MP_Rooftops_RoofRound_Ehole_Gold_Test_2026_08\GOWJ_MP_Rooftops_RoofRound_Ehole_GOLD_TEST.zip'))

$reportRoot = Join-Path $ArchiveRoot '03_REPORTS_AND_PROOFS\GOWJ_Xbox360_2013'
$reportFiles = @(Get-ChildItem -LiteralPath $reportRoot -File -Recurse)
$byExtension = @(
    $reportFiles |
        Group-Object { if ($_.Extension) { $_.Extension.ToLowerInvariant() } else { '<none>' } } |
        Sort-Object Name |
        ForEach-Object {
            [ordered]@{
                extension = $_.Name
                files = $_.Count
                bytes = [long](($_.Group | Measure-Object Length -Sum).Sum)
            }
        }
)

$manifest = [ordered]@{
    generatedAt = [DateTime]::UtcNow.ToString('yyyy-MM-dd')
    mode = 'copy-preserve-source'
    sourceRoot = '${GEARS_RESEARCH_ARCHIVE}'
    notes = @(
        'No source item was deleted or moved.',
        'No proprietary package, decoded image, FBX, Blender, audio, or video payload was copied into Git.',
        'Legacy tools and the folded database are byte-preserved; selected Jack reports replace machine-specific roots with portable tokens.',
        'The prebuilt native decoder, Python caches, expanded UModel listings, and generated proof ZIP remain external-only.'
    )
    items = $items
    externalOnly = $external
    externalReportTreeSummary = [ordered]@{
        source = '03_REPORTS_AND_PROOFS/GOWJ_Xbox360_2013'
        files = $reportFiles.Count
        bytes = [long](($reportFiles | Measure-Object Length -Sum).Sum)
        byExtension = $byExtension
    }
}

$output = Join-Path $RepositoryRoot 'inventory\legacy-migration.json'
[System.IO.File]::WriteAllText(
    $output,
    (($manifest | ConvertTo-Json -Depth 8) + [Environment]::NewLine),
    [System.Text.UTF8Encoding]::new($false)
)
Write-Host "Wrote $output with $($items.Count) migrated items and $($external.Count) external-only items."
