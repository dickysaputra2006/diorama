# Server statis untuk Diorama Tiwah (pengganti python -m http.server).
# Jalankan dari folder ini: powershell -NoProfile -ExecutionPolicy Bypass -File .\serve.ps1
# Root = .\web, alamat http://localhost:8000/

param([int]$Port = 8000)

$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot 'web'
if (-not (Test-Path -LiteralPath $root)) {
    Write-Host "Folder web tidak ditemukan di $root"
    exit 1
}
$rootFull = (Resolve-Path -LiteralPath $root).Path
$prefix = "http://localhost:${Port}/"

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add($prefix)
try {
    $listener.Start()
} catch {
    Write-Host "Port $Port tidak bisa dipakai: $($_.Exception.Message)"
    exit 1
}

$mime = @{
    '.html' = 'text/html; charset=utf-8'
    '.js'   = 'text/javascript; charset=utf-8'
    '.css'  = 'text/css; charset=utf-8'
    '.json' = 'application/json; charset=utf-8'
    '.glb'  = 'model/gltf-binary'
    '.png'  = 'image/png'
    '.jpg'  = 'image/jpeg'
    '.jpeg' = 'image/jpeg'
    '.svg'  = 'image/svg+xml'
    '.ico'  = 'image/x-icon'
    '.txt'  = 'text/plain; charset=utf-8'
}

Write-Host "Server jalan di $prefix (root: $rootFull)."
Write-Host "Buka $prefix lalu tutup jendela ini untuk menghentikan server."

while ($listener.IsListening) {
    $context = $listener.GetContext()
    $request = $context.Request
    $response = $context.Response
    try {
        $response.Headers['Cache-Control'] = 'no-cache'
        $relative = [System.Uri]::UnescapeDataString($request.Url.AbsolutePath).TrimStart('/')
        if ($relative -eq '') { $relative = 'index.html' }
        $candidate = Join-Path $rootFull $relative.Replace('/', '\')
        $path = $null
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            $path = (Resolve-Path -LiteralPath $candidate).Path
        }
        if ($null -eq $path -or -not $path.StartsWith($rootFull, [System.StringComparison]::OrdinalIgnoreCase)) {
            $response.StatusCode = 404
            $bytes = [System.Text.Encoding]::UTF8.GetBytes('404 tidak ditemukan')
            $response.ContentType = 'text/plain; charset=utf-8'
        } else {
            $extension = [System.IO.Path]::GetExtension($path).ToLowerInvariant()
            $response.StatusCode = 200
            $response.ContentType = if ($mime.ContainsKey($extension)) { $mime[$extension] } else { 'application/octet-stream' }
            $bytes = [System.IO.File]::ReadAllBytes($path)
        }
        $response.ContentLength64 = $bytes.Length
        if ($request.HttpMethod -ne 'HEAD') {
            $response.OutputStream.Write($bytes, 0, $bytes.Length)
        }
    } catch {
        $response.StatusCode = 500
    } finally {
        $response.Close()
    }
}
