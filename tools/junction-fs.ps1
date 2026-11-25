<#
Build a test Vita file system that reads a real one without being able to change it.

Everything is a junction to the source file system, except:
  * ux0/user: a copy (the saves a test run writes);
  * ux0/app/<TitleId>: a real folder whose subfolders are junctions, except `resource` (a real
    folder: its files, such as config.ini, copied, its folders linked), and whose files are copies;
  * ux0/rePatch: a copy, if the source has one (mods a test installs stay in the copy).

usage: powershell -NoProfile -File tools/junction-fs.ps1 -Source <fs> -Dest <new folder> -TitleId <id>
#>
param(
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Dest,
    [Parameter(Mandatory = $true)][string]$TitleId
)
$ErrorActionPreference = 'Stop'
if (Test-Path $Dest) { throw "$Dest exists: pick a new folder" }
New-Item -ItemType Directory -Path $Dest | Out-Null

function Link($from, $to) { New-Item -ItemType Junction -Path $to -Target $from | Out-Null }

foreach ($e in Get-ChildItem -Force $Source) {
    if ($e.Name -ne 'ux0') {
        if ($e.PSIsContainer) { Link $e.FullName (Join-Path $Dest $e.Name) }
        else { Copy-Item $e.FullName (Join-Path $Dest $e.Name) }
    }
}
$srcUx0 = Join-Path $Source 'ux0'
$ux0 = Join-Path $Dest 'ux0'
New-Item -ItemType Directory -Path $ux0 | Out-Null
foreach ($e in Get-ChildItem -Force $srcUx0) {
    $to = Join-Path $ux0 $e.Name
    switch ($e.Name) {
        'user' { Copy-Item -Recurse $e.FullName $to }
        'rePatch' { Copy-Item -Recurse $e.FullName $to }
        'app' {
            New-Item -ItemType Directory -Path $to | Out-Null
            foreach ($a in Get-ChildItem -Force $e.FullName) {
                $appTo = Join-Path $to $a.Name
                if ($a.Name -ne $TitleId) { Link $a.FullName $appTo; continue }
                New-Item -ItemType Directory -Path $appTo | Out-Null
                foreach ($f in Get-ChildItem -Force $a.FullName) {
                    $fTo = Join-Path $appTo $f.Name
                    if ($f.PSIsContainer -and $f.Name -eq 'resource') {
                        # a real folder: its files (settings such as config.ini) copied, its folders linked
                        New-Item -ItemType Directory -Path $fTo | Out-Null
                        foreach ($r in Get-ChildItem -Force $f.FullName) {
                            $rTo = Join-Path $fTo $r.Name
                            if ($r.PSIsContainer) { Link $r.FullName $rTo } else { Copy-Item $r.FullName $rTo }
                        }
                    }
                    elseif ($f.PSIsContainer) { Link $f.FullName $fTo }
                    else { Copy-Item $f.FullName $fTo }
                }
            }
        }
        default {
            if ($e.PSIsContainer) { Link $e.FullName $to } else { Copy-Item $e.FullName $to }
        }
    }
}
Write-Output "test file system: $Dest (reads $Source; ux0/user, ux0/rePatch and ux0/app/$TitleId/resource are copies)"
