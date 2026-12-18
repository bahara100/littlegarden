# PowerShell 7. Apply after legs.gd. Edit only the body entry in each Pixelorama archive.
param([switch]$Apply)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$walk = (Get-Item $PSScriptRoot).Parent.FullName
$art = Split-Path $walk
$q = Get-Content "$art/snow-white-idle-96-v2/source/recipe.json" -Raw | ConvertFrom-Json -AsHashtable
$palette = Get-Content "$art/snow-white-idle-v1/palette.json" -Raw | ConvertFrom-Json
$colors = [hashtable]::new([StringComparer]::Ordinal)
$colors['.'] = [Drawing.Color]::FromArgb(0)
for ($i=0; $i -lt $palette.Count; $i++) {
    $colors[[string]$q.codes[$i]] = [Drawing.ColorTranslator]::FromHtml($palette[$i])
}
function Read-Cell($zip,$name) {
    $stream = $zip.GetEntry($name).Open()
    $buf = [byte[]]::new(65536)
    try { $stream.ReadExactly($buf,0,$buf.Length) } finally { $stream.Dispose() }
    return ,$buf
}
function Read-BitmapCopy($path) {
    # Avoid a file lock and retain RGB in fully transparent pixels.
    $stream = [IO.MemoryStream]::new([IO.File]::ReadAllBytes($path))
    $sources.Add($stream)
    return [Drawing.Bitmap]::new($stream)
}
function Update-WalkCell($dir,$reverse,$frame) {
    $sources = [Collections.Generic.List[IO.MemoryStream]]::new()
    $key = "walk-$dir-$frame"
    $fix = $q.walk_leg_connections[$key]
    $path = "$walk/snow-white-walk-96-$dir-v2.pxo"
    $memory = [IO.MemoryStream]::new()
    $bytes = [IO.File]::ReadAllBytes($path)
    $memory.Write($bytes,0,$bytes.Length)
    $memory.Position = 0
    $zip = [IO.Compression.ZipArchive]::new($memory,'Update',$true)
    $entry = "image_data/frames/$frame/layer_2"
    $body = Read-Cell $zip $entry
    if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($body)) -ne $fix.before_rgba) {
        throw "$key requires the unpatched body after legs.gd"
    }
    $head = Read-Cell $zip "image_data/frames/$frame/layer_3"
    $layer = Read-BitmapCopy ("$walk/layers/body-$key.png")
    $full = Read-BitmapCopy ("$walk/$key.png")
    $strip = Read-BitmapCopy ("$walk/walk-$dir.png")
    $mirror = Read-BitmapCopy ("$walk/walk-$reverse.png")
    foreach ($row in $fix.rows) {
        $x0,$y,$before,$after = $row
        if ($before.Length -ne $after.Length) { throw "Invalid row $y" }
        for ($i=0; $i -lt $after.Length; $i++) {
            $x = $x0+$i
            $at = 4*(128*$y+$x)
            $src = $colors[[string]$before[$i]]
            $dst = $colors[[string]$after[$i]]
            $original = [Drawing.Color]::FromArgb($body[$at+3],$body[$at],$body[$at+1],$body[$at+2])
            if ($original.ToArgb() -ne $src.ToArgb() -or $head[$at+3] -ne 0) { throw "$key at $x,$y" }
            $body[$at]=$dst.R; $body[$at+1]=$dst.G; $body[$at+2]=$dst.B; $body[$at+3]=$dst.A
            $layer.SetPixel($x,$y,$dst)
            $full.SetPixel($x,$y,$dst)
        }
    }
    $stream = $zip.GetEntry($entry).Open()
    $stream.Write($body,0,$body.Length)
    $stream.Dispose()
    $zip.Dispose()
    $offset = 128*($frame-1)
    foreach ($sheet in $strip,$mirror) {
        if ($sheet -eq $mirror) { $full.RotateFlip('RotateNoneFlipX') }
        $g = [Drawing.Graphics]::FromImage($sheet)
        $g.CompositingMode = 'SourceCopy'
        $g.DrawImageUnscaled($full,$offset,0)
        $g.Dispose()
        if ($Apply) {
            $target = if ($sheet -eq $strip) { $dir } else { $reverse }
            $full.Save("$walk/walk-$target-$frame.png",[Drawing.Imaging.ImageFormat]::Png)
            $sheet.Save("$walk/walk-$target.png",[Drawing.Imaging.ImageFormat]::Png)
        }
    }
    if ($Apply) {
        $layer.Save("$walk/layers/body-$key.png",[Drawing.Imaging.ImageFormat]::Png)
        [IO.File]::WriteAllBytes($path,$memory.ToArray())
    }
    foreach ($obj in $strip,$mirror,$layer,$full,$memory) { $obj.Dispose() }
    foreach ($source in $sources) { $source.Dispose() }
}
Update-WalkCell se sw 2
Update-WalkCell ne nw 4
