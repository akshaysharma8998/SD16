# Verify the guest build without running any EDA program on Windows.
[CmdletBinding()]
param(
    [string]$Directory = (Join-Path $PSScriptRoot '..\build\review-digital6'),
    [switch]$CompareSources
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$folder = (Resolve-Path -LiteralPath $Directory).Path
$manifest = Get-Content -LiteralPath (Join-Path $folder 'SHA256SUMS')
$seen = @{}
$sourceCount = 0
foreach ($line in $manifest) {
    if ($line -notmatch '^([a-f0-9]{64})  ([a-zA-Z0-9_.+/-]+)$') {
        throw "Invalid manifest row $line"
    }
    $hash = $Matches[1]
    $name = $Matches[2]
    if ($name.StartsWith('/') -or $name.Split('/') -contains '..' -or $seen.ContainsKey($name)) {
        throw "Unexpected or repeated path $name"
    }
    $seen[$name] = $true
    $file = Join-Path $folder $name
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ne $hash) {
        throw "Checksum mismatch in $name"
    }
    if ($CompareSources -and $name.StartsWith('source/')) {
        $local = Join-Path $project $name.Substring(7)
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $local).Hash -ne $hash) {
            throw "Workspace has changed since export. Check $name"
        }
        $sourceCount++
    }
}
foreach ($required in @('digital/gds/sd16_pro_dig_top.gds','rc/dac_rc_diff.gds',
                           'analog/rev2/summary.json','digital.json','sim/loopback.json',
                           'sim/band.json','source/Makefile','release.log','environment.log')) {
    if (!$seen.ContainsKey($required)) { throw "Missing $required" }
}
Write-Output "Verified $($seen.Count) manifest entries and compared $sourceCount local source files."
