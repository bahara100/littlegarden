$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$walk = (Get-Item $PSScriptRoot).Parent.FullName
$art = Split-Path $walk
$ink = '#182940'
$slate = '#435970'
$paper = '#F5F8FA'
$teal = '#006961'
$ground = '#D1DDE6'
function New-ReviewBoard([int]$height) {
    $script:board = [Drawing.Bitmap]::new(1032,$height)
    $script:g = [Drawing.Graphics]::FromImage($board)
    $g.Clear([Drawing.ColorTranslator]::FromHtml($paper))
    $g.TextRenderingHint = 'AntiAliasGridFit'
}
function Add-Label($x,$y,$str,$size,$color,$style='Regular') {
    $font = [Drawing.Font]::new('Malgun Gothic',[single]$size,[Drawing.FontStyle]$style,'Pixel')
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))
    $g.DrawString($str,$font,$brush,[single]$x,[single]$y)
    $brush.Dispose()
    $font.Dispose()
}
function Add-Panel($x,$label,$bmp,$ox,$oy,$size,$width,$height,$top=100) {
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($ground))
    $g.FillRectangle($brush,$x,$top,($width*$size),($height*$size))
    if($label){ Add-Label $x ($top-36) $label 18 $teal Bold }
    for($j=0;$j -lt $height;$j++) {
        for($i=0;$i -lt $width;$i++) {
            $pixel = $bmp.GetPixel(($ox+$i),($oy+$j))
            if($pixel.A -eq 0){continue}
            $brush.Color = $pixel
            $g.FillRectangle($brush,($x+$i*$size),($top+$j*$size),$size,$size)
        }
    }
    $brush.Dispose()
}
function Save-ReviewBoard($name) {
    $board.Save("$walk/$name.png",[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $board.Dispose()
}
$se2 = [Drawing.Bitmap]::new("$walk/walk-se-2.png")
$se4 = [Drawing.Bitmap]::new("$walk/walk-se-4.png")
$base = [Drawing.Bitmap]::new("$art/garden-body-walk-se-v20/frame-2.png")
New-ReviewBoard 442
Add-Label 16 12 '스노우화이트  /  SE 걷기     ·     다리 교대' 26 $ink Bold
Add-Label 808 23 '목부터 발까지  5배 확대' 16 $slate
Add-Panel 20 '02    오른다리 접힘' $se2 32 64 5 64 54
Add-Panel 356 '04    오른다리 지지' $se4 32 64 5 64 54
Add-Panel 692 '02    공통 베이스 SE V20' $base 16 40 5 64 54
Add-Label 17 383 '붕대 아래로 무릎이 드러나고' 16 $ink
Add-Label 17 406 '오른발이 화면 왼쪽 뒤로 들립니다.' 16 $ink
Add-Label 353 383 '붕대가 곧게 선 오른다리에 있고' 16 $ink
Add-Label 353 406 '먼 왼발이 뒤로 접힙니다.' 16 $ink
Add-Label 689 383 '두 허벅지 사이 선이 무릎을 돌아' 16 $ink
Add-Label 689 406 '왼쪽 지지 다리와 구분됩니다.' 16 $ink
Save-ReviewBoard 'se2-joints-5x'
New-ReviewBoard 486
Add-Label 16 12 'SE 02    /    베이스와 다리 윤곽' 26 $ink Bold
Add-Label 695 23 '다리 영역  x57–75  ·  y93–114     /     10배' 16 $slate
Add-Panel 20 '공통 베이스  02' $base 34 63 10 32 30
Add-Panel 356 '스노우화이트  02  +  베이스 선' $se2 50 87 10 32 30
Add-Panel 692 '스노우화이트  02' $se2 50 87 10 32 30
$edge = [Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#00FFCF'),2)
$seam = [Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#FF905F'),3)
for($y=93;$y -le 113;$y++) {
    for($x=57;$x -le 75;$x++) {
        $u=$x-16; $v=$y-24
        if(!$base.GetPixel($u,$v).A){continue}
        $a=356+10*($x-50); $b=100+10*($y-87)
        if(!$base.GetPixel(($u-1),$v).A){$g.DrawLine($edge,$a,$b,$a,($b+10))}
        if(!$base.GetPixel(($u+1),$v).A){$g.DrawLine($edge,($a+10),$b,($a+10),($b+10))}
        if(!$base.GetPixel($u,($v-1)).A){$g.DrawLine($edge,$a,$b,($a+10),$b)}
        if(!$base.GetPixel($u,($v+1)).A){$g.DrawLine($edge,$a,($b+10),($a+10),($b+10))}
    }
}
# Centres of the dark divider pixels in the hidden SE2 guide.
$xs = 71,71,71,70,70,69,67,66,66,66,66,66,65,64
for($j=0;$j -lt $xs.Length;$j++){
    $x=$xs[$j]; $y=94+$j
    if($base.GetPixel(($x-16),($y-24)).R -gt 150){throw "Divider $x $y"}
    $a=361+10*($x-50); $b=105+10*($y-87)
    if($j){$g.DrawLine($seam,$prev,($b-10),$a,$b)}
    $prev=$a
}
$edge.Dispose(); $seam.Dispose()
Add-Label 17 414 '민트색은 베이스 외곽선, 주황색은 두 다리가 겹치는 곳의 경계입니다.' 17 $ink Bold
Add-Label 17 445 '오른발 밑면 107행   /   왼발 접지 112행      ·      93–98행의 바깥선을 부츠 윗단과 같은 x72에 맞췄습니다.' 16 $slate
Save-ReviewBoard 'se2-overlay-10x'
$base.Dispose(); $se4.Dispose()

# Reconstruct only the two previous composites in memory, using the recorded source pixels.
$recipe = Get-Content "$art/snow-white-idle-96-v2/source/recipe.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$palette = Get-Content "$art/snow-white-idle-v1/palette.json" -Raw | ConvertFrom-Json
function Set-ReviewRows($copy,$rows,$column) {
    foreach($row in $rows) {
        $x,$y,$src,$dst = $row
        $src = $row[$column]
        for($i=0;$i -lt $src.Length;$i++){
            $color = [Drawing.Color]::FromArgb(0)
            if($src[$i] -ne '.'){
                $color = [Drawing.ColorTranslator]::FromHtml($palette[$recipe.codes.IndexOf($src[$i])])
            }
            $copy.SetPixel(($x+$i),$y,$color)
        }
    }
}
function Get-PreviousFrame($current,$key) {
    $copy = $current.Clone()
    $fix = $recipe.walk_leg_connections.$key
    Set-ReviewRows $copy $fix.rows 2
    if ($fix.previous_rows) { Set-ReviewRows $copy $fix.previous_rows 3 }
    return $copy
}
$old = Get-PreviousFrame $se2 'walk-se-2'
$preview = $se2.Clone()
foreach ($y in 94..96) { $preview.SetPixel(71,$y,$old.GetPixel(71,$y)) }
New-ReviewBoard 476
Add-Label 16 12 'SE 02    /    부츠 윗단에 맞춘 바깥선' 26 $ink Bold
Add-Label 800 23 '골반부터 발까지  10배 확대' 16 $slate
Add-Panel 20 '수정 전' $old 50 87 10 32 30
Add-Panel 356 '빨간 선 기준 시안    ·    x72' $preview 50 87 10 32 30
Add-Panel 692 '적용본    ·    겹친 선 정리' $se2 50 87 10 32 30
Add-Label 17 410 '93–98행의 바깥선을 x72로 옮기고 안쪽에 겹친 검은 선 세 칸을 피부 음영으로 바꿨습니다.' 17 $ink Bold
Add-Label 17 439 '부츠 모양과 발 방향은 그대로입니다. 오른발은 107행, 왼발은 112행까지 닿습니다.' 16 $slate
Save-ReviewBoard 'se2-before-after-10x'
$old.Dispose(); $preview.Dispose(); $se2.Dispose()

$ne4 = [Drawing.Bitmap]::new("$walk/walk-ne-4.png")
$base = [Drawing.Bitmap]::new("$art/garden-body-walk-ne-v8/frame-4.png")
$old = Get-PreviousFrame $ne4 'walk-ne-4'
$green = '#009854'
$sky = '#20B9F1'
$pink = '#F25291'
$purple = '#803CC9'
# Draw the occluded leg first. Points use the 128 px canvas, even on the 96 px guide.
function Add-Track($left,$color,$points,$hidden=-1) {
    $c = [Drawing.ColorTranslator]::FromHtml($color)
    $pen = [Drawing.Pen]::new($c,5)
    $rim = [Drawing.Pen]::new([Drawing.Color]::White,9)
    $dot = [Drawing.SolidBrush]::new($c)
    for($k=0;$k -lt $points.Count;$k+=2) {
        $x = $left+5+10*($points[$k]-48)
        $y = 465+10*($points[$k+1]-87)
        if($k) {
            if ($k -eq $hidden) {
                for ($n=1; $n -lt 10; $n++) {
                    $cx = [int]($px+($x-$px)*$n/10)
                    $cy = [int]($py+($y-$py)*$n/10)
                    $g.FillEllipse([Drawing.Brushes]::White,($cx-5),($cy-5),10,10)
                    $g.FillEllipse($dot,($cx-3),($cy-3),6,6)
                }
            } else {
                $g.DrawLine($rim,$px,$py,$x,$y)
                $g.DrawLine($pen,$px,$py,$x,$y)
            }
        }
        $px=$x; $py=$y
    }
    for($k=0;$k -lt $points.Count;$k+=2) {
        $x = $left+5+10*($points[$k]-48)
        $y = 465+10*($points[$k+1]-87)
        $g.FillEllipse([Drawing.Brushes]::White,($x-8),($y-8),16,16)
        $g.FillEllipse($dot,($x-5),($y-5),10,10)
    }
    $rim.Dispose(); $pen.Dispose(); $dot.Dispose()
}
New-ReviewBoard 852
Add-Label 16 12 'NE 04    /    허벅지에서 부츠까지' 26 $ink Bold
Add-Label 472 22 '● 오른쪽 허벅지' 15 $green Bold
Add-Label 596 22 '● 접힌 발' 15 '#007BA6' Bold
Add-Label 696 22 '● 왼쪽 허벅지' 15 $pink Bold
Add-Label 806 22 '● 딛는 발' 15 $purple Bold
Add-Label 930 22 '10배 확대' 16 $slate
Add-Panel 20 '수정 전    ·    복원본' $old 48 87 10 32 30
Add-Panel 356 '수정 후' $ne4 48 87 10 32 30
Add-Panel 692 '숨긴 베이스    ·    NE V8  04' $base 32 63 10 32 30
Add-Panel 20 '수정 후    ·    뒤에 가린 왼다리' $ne4 48 87 10 32 30 460
Add-Panel 356 '수정 후    ·    오른다리가 앞' $ne4 48 87 10 32 30 460
Add-Panel 692 '베이스    ·    같은 순서로 겹침' $base 32 63 10 32 30 460
foreach ($left in 20,356,692) {
    Add-Track $left $pink @(59,92,60,94)
    Add-Track $left $purple @(60,94,62,109,64,111) 2
    if ($left -ne 20) {
        Add-Track $left $green @(70,91,69,96)
        Add-Track $left $sky @(69,96,64,98,60,103)
    }
}
Add-Label 17 776 '오른다리는 붕대 아래에서 화면 왼쪽으로 꺾입니다. 밑창을 보이는 오른발이 왼다리를 가립니다.' 17 $ink Bold
Add-Label 17 807 '보라색 점선은 가려진 경로입니다. 왼발은 왼쪽 허벅지 아래에서 113행까지 닿습니다.' 16 $slate
Save-ReviewBoard 'ne4-before-after-base-10x'
$old.Dispose(); $ne4.Dispose(); $base.Dispose()

New-ReviewBoard 1150
Add-Label 16 12 '스노우화이트   /   네 방향 접지 비교' 26 $ink Bold
Add-Label 638 23 '2배 확대     ·     선은 114행의 위쪽 경계' 16 $slate
$labels = '01','02','03','04'
$dirs = 'se','sw','ne','nw'
# Copy exact pixels. DrawImageUnscaled can resample a re-saved PNG when DPI differs.
$four = [Drawing.Bitmap]::new(512,512)
for($i=0;$i -lt 4;$i++){Add-Label (116+228*$i) 65 $labels[$i] 18 $teal Bold}
$line = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#008178'))
for($row=0;$row -lt 4;$row++){
    $dir=$dirs[$row]; $y=102+248*$row
    $strip = [Drawing.Bitmap]::new("$walk/walk-$dir.png")
    for ($v=0; $v -lt 128; $v++) {
        for ($u=0; $u -lt 512; $u++) {
            $four.SetPixel($u,(128*$row+$v),$strip.GetPixel($u,$v))
        }
    }
    $strip.Dispose()
    Add-Label 18 ($y+89) $dir.ToUpper() 24 $ink Bold
    Add-Label 18 ($y+202) '114' 16 $teal Bold
    for($i=0;$i -lt 4;$i++){
        $pic=[Drawing.Bitmap]::new("$walk/walk-$dir-$($i+1).png")
        $x=84+228*$i
        Add-Panel $x '' $pic 10 8 2 108 120 $y
        for($u=0;$u -lt 108;$u++) {
            if(!$pic.GetPixel((10+$u),114).A) { $g.FillRectangle($line,($x+2*$u),($y+212),2,2) }
        }
        $pic.Dispose()
    }
}
$line.Dispose()
$four.Save("$walk/walk-four.png",[Drawing.Imaging.ImageFormat]::Png)
$four.Dispose()
Add-Label 18 1104 '지지발의 마지막 픽셀은 SE·SW 2번에서 112행, NE·NW 4번에서 113행입니다.' 16 $slate
Save-ReviewBoard 'walk-ground-114'
