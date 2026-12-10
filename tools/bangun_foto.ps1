$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$references = Join-Path $root 'references'
$web = Join-Path $root 'web'
$photos = Join-Path $web 'foto'
$rows = Import-Csv -LiteralPath (Join-Path $references 'SUMBER_GAMBAR.csv') -Encoding UTF8
$allowed = @('CC BY-SA 3.0', 'CC BY-SA 4.0', 'Public domain')

$selection = [ordered]@{
    sapundu = @(
        'Sapundu_Hatue_lelaki'
        'Sapundu_Bawi_perempuan'
        'Sapundu_Rahu_Nyampang_sepasang'
        'Sapundu_Embak_Bakas_lelaki_tua'
        'Sapundu_Haramaung_macan_dahan'
        'Sapundu_Sambali_makhluk_mistis'
        'Sapundu_Hatue_1_di_upacara_Tiwah'
        'Sandung_Toepak_Ukiran_wajah_patung'
    )
    sandung = @(
        'SANDUNG_SOEKAH'
        'Sapundu_dan_Sandung_Museum_Balanga'
        'Sandung_1_sisi_berhias'
        'Sandung_Damang_Simal_Penyang_001'
        'Sandung_Keratun_jenis'
        'Sandung_Munduk_jenis'
        'Tropenmuseum_sandung_Pangkoh_Kahayan'
    )
    'sandung-atap' = @(
        $rows | Where-Object elemen_diorama -eq 'Ornamen/Tekstur Sandung' |
            ForEach-Object { [IO.Path]::GetFileNameWithoutExtension($_.nama_file) }
    )
    'sangkai-raya' = @('Tropenmuseum_tiang_sanggaran_dekat_sandung')
    manganjan = @('Busana_pria_sangkarut_lawung')
    garantung = @('Gong_Garantung', 'Katambung_gendang', 'Tropenmuseum_gendang_Tiwah_A-2867')
    basir = @('Katil_Garing_tempat_duduk_Basir')
    'wadah-tulang' = @('Runi_peti_jenazah', 'Tropenmuseum_tiang_Tiwah_dan_guci_blanga')
    'hewan-kurban' = @('Tropenmuseum_tiang_kurban_A-4321')
    'balai-upacara' = @()
}

$manifest = [ordered]@{}
$originals = [ordered]@{}
foreach ($id in $selection.Keys) {
    $manifest[$id] = @(
        foreach ($name in $selection[$id]) {
            $match = @($rows | Where-Object { [IO.Path]::GetFileNameWithoutExtension($_.nama_file) -eq $name })
            if ($match.Count -ne 1) { throw "Harus ada satu baris CSV untuk ${name}." }
            $row = $match[0]
            if ($row.lisensi -cnotin $allowed) { throw "Lisensi ${name}: $($row.lisensi)" }
            $original = Join-Path (Join-Path $references $row.folder) $row.nama_file
            if (-not (Test-Path -LiteralPath $original -PathType Leaf)) { throw "Foto sumber hilang: $original" }
            $originals[$name] = $original
            [ordered]@{
                file = "./foto/$name.jpg"
                thumb = "./foto/thumb/$name.jpg"
                judul = $row.keterangan
                pembuat = $row.pembuat
                lisensi = $row.lisensi
                platform = $row.platform
                sumber = $row.halaman_sumber
            }
        }
    )
}

Add-Type -AssemblyName System.Drawing
$jpeg = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'

function Save-Jpeg {
    param($Image, [double]$Scale, [long]$Quality, [string]$Path)

    $width = [Math]::Max(1, [int][Math]::Round($Image.Width * $Scale))
    $height = [Math]::Max(1, [int][Math]::Round($Image.Height * $Scale))
    $bitmap = [Drawing.Bitmap]::new($width, $height, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $parameters = [Drawing.Imaging.EncoderParameters]::new(1)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.Clear([Drawing.Color]::White)
        $graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $graphics.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $graphics.DrawImage($Image, 0, 0, $width, $height)
        $parameters.Param[0] = [Drawing.Imaging.EncoderParameter]::new([Drawing.Imaging.Encoder]::Quality, $Quality)
        $bitmap.Save($Path, $jpeg, $parameters)
    }
    finally {
        $graphics.Dispose()
        $parameters.Dispose()
        $bitmap.Dispose()
    }
}

$staging = Join-Path ([IO.Path]::GetTempPath()) ("galeri-tiwah-" + [Guid]::NewGuid())
$stagedFiles = [ordered]@{}
try {
    [IO.Directory]::CreateDirectory($staging) | Out-Null
    foreach ($name in $originals.Keys) {
        $image = [Drawing.Image]::FromFile($originals[$name])
        try {
            $file = Join-Path $staging "$name.jpg"
            $thumb = Join-Path $staging "$name.thumb.jpg"
            $stagedFiles[$file] = Join-Path $photos "$name.jpg"
            $stagedFiles[$thumb] = Join-Path (Join-Path $photos 'thumb') "$name.jpg"
            $scale = [Math]::Min(1.0, 1280 / [Math]::Max($image.Width, $image.Height))
            Save-Jpeg $image $scale 82 $file
            Save-Jpeg $image (240 / $image.Width) 75 $thumb
        }
        finally {
            $image.Dispose()
        }
    }

    $bytes = (Get-ChildItem -LiteralPath $staging -File | Measure-Object Length -Sum).Sum
    if (Test-Path -LiteralPath $photos) {
        $bytes += (Get-ChildItem -LiteralPath $photos -Recurse -File -Force |
            Where-Object { $_.FullName -notin $stagedFiles.Values } | Measure-Object Length -Sum).Sum
    }
    if ($bytes -gt 8000000) { throw "Total web/foto melebihi 8 MB: $bytes byte." }

    [IO.Directory]::CreateDirectory((Join-Path $photos 'thumb')) | Out-Null
    foreach ($file in $stagedFiles.Keys) {
        Copy-Item -LiteralPath $file -Destination $stagedFiles[$file] -Force
    }
    $json = ConvertTo-Json -InputObject $manifest -Depth 4
    [IO.File]::WriteAllText((Join-Path $web 'content/foto.json'), $json + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
    Write-Output "$($originals.Count) foto, $bytes byte di web/foto."
}
finally {
    foreach ($file in $stagedFiles.Keys) {
        [IO.File]::Delete($file)
    }
    if ([IO.Directory]::Exists($staging)) { [IO.Directory]::Delete($staging) }
}
