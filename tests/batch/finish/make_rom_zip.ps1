# Collects data + every referenced mesh of the izu mod into one zip that can be extracted into Stormworks\rom
param([string]$Root)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Root = [IO.Path]::GetFullPath($Root)
$out = [IO.Path]::Combine($Root, '_write', 'izu_rom.zip')
$tmp = $out + '.tmp'
$tiles = [IO.Path]::Combine($Root, 'data', 'tiles')
$set = New-Object 'System.Collections.Generic.SortedDictionary[string,string]'
$miss = New-Object 'System.Collections.Generic.List[string]'
$rx = New-Object Text.RegularExpressions.Regex '"(meshes/[^"]+)"'
foreach ($f in [IO.Directory]::GetFiles([IO.Path]::Combine($Root, 'data'), '*', 'AllDirectories')) {
  $set[$f.Substring($Root.Length).TrimStart('\', '/').Replace('\', '/')] = $f
}
foreach ($f in [IO.Directory]::GetFiles($tiles, '*.xml')) {
  foreach ($m in $rx.Matches([IO.File]::ReadAllText($f))) {
    $p = $m.Groups[1].Value
    if ($set.ContainsKey($p)) { continue }
    $q = [IO.Path]::Combine($Root, $p.Replace('/', [string][IO.Path]::DirectorySeparatorChar))
    if ([IO.File]::Exists($q)) { $set[$p] = $q } elseif ($p.StartsWith('meshes/sw_')) { $miss.Add($p) }
  }
}
if ($miss.Count -gt 0) { Write-Host "ERROR: $($miss.Count) mesh files are missing. First: $($miss[0])"; exit 1 }
Write-Host "$($set.Count) files"
if ([IO.File]::Exists($tmp)) { [IO.File]::Delete($tmp) }
$zip = [IO.Compression.ZipFile]::Open($tmp, 'Create')
$n = 0
try {
  foreach ($k in $set.Keys) {
    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $set[$k], $k, 'Optimal')
    $n++
    if ($n % 500 -eq 0) { Write-Host "  $n / $($set.Count)" }
  }
} finally { $zip.Dispose() }
if ([IO.File]::Exists($out)) { [IO.File]::Delete($out) }
[IO.File]::Move($tmp, $out)
Write-Host ("OK - izu_rom.zip  {0:N0} MB" -f ((New-Object IO.FileInfo $out).Length / 1MB))
exit 0
