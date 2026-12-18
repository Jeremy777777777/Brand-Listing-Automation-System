#Requires -Version 7.0
[CmdletBinding()]
param(
    [string] $InputFolder = (Join-Path $env:LOCALAPPDATA 'Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalCache\Microsoft\IrisService'),
    [string] $BackupFolder,
    [string] $SquareFolder,
    [ValidateRange(1, 8192)] [int] $TargetSize = 2000,
    [hashtable] $CropPositions = @{}
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$sourceRoot = (Resolve-Path -LiteralPath $InputFolder).ProviderPath
$outputRoots = @{}
foreach ($entry in @{ backup = $BackupFolder; square = $SquareFolder }.GetEnumerator()) {
    if (-not $entry.Value) { continue }
    $root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($entry.Value)
    if ($root.TrimEnd('\') -eq $sourceRoot.TrimEnd('\')) { throw 'Choose an output folder distinct from the source.' }
    $null = [System.IO.Directory]::CreateDirectory($root)
    $outputRoots[$entry.Key] = $root
}
if ($outputRoots.backup -and $outputRoots.backup -eq $outputRoots.square) { throw 'Choose distinct backup and square folders.' }

$files = @(Get-ChildItem -LiteralPath $sourceRoot -File -Recurse | Where-Object {
    $path = $_.FullName
    $_.Extension -match '^\.(jpe?g|png)$' -and -not @($outputRoots.Values | Where-Object {
        $path.StartsWith($_.TrimEnd('\') + '\', [System.StringComparison]::OrdinalIgnoreCase)
    }).Count
} | Sort-Object FullName)

$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$parameters = [System.Drawing.Imaging.EncoderParameters]::new(1)
$parameters.Param[0] = [System.Drawing.Imaging.EncoderParameter]::new([System.Drawing.Imaging.Encoder]::Quality, [long]96)
$attributes = [System.Drawing.Imaging.ImageAttributes]::new()
$attributes.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
$destinationRectangle = [System.Drawing.Rectangle]::new(0, 0, $TargetSize, $TargetSize)
$orientation = @{
    2 = 'RotateNoneFlipX'; 3 = 'Rotate180FlipNone'; 4 = 'Rotate180FlipX'; 5 = 'Rotate90FlipX'
    6 = 'Rotate90FlipNone'; 7 = 'Rotate270FlipX'; 8 = 'Rotate270FlipNone'
}

try {
    foreach ($file in $files) {
        $relative = [System.IO.Path]::GetRelativePath($sourceRoot, $file.FullName).Replace('\', '/')
        $result = [ordered]@{ relativePath = $relative; width = $null; height = $null; status = $null; squarePath = $null; sha256 = $null; error = $null }
        $photo = $null
        try {
            if ($outputRoots.backup) {
                $backup = Join-Path $outputRoots.backup $relative
                $null = [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($backup))
                if (-not (Test-Path -LiteralPath $backup)) { [System.IO.File]::Copy($file.FullName, $backup) }
                if ((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $backup).Hash) { throw 'The backup path contains different bytes.' }
            }

            $photo = [System.Drawing.Image]::FromFile($file.FullName, $true)
            if ($photo.PropertyIdList -contains 274) {
                $tag = [BitConverter]::ToUInt16($photo.GetPropertyItem(274).Value, 0)
                if ($orientation.ContainsKey([int]$tag)) { $photo.RotateFlip([System.Drawing.RotateFlipType]$orientation[[int]$tag]) }
            }
            $result.width = $photo.Width
            $result.height = $photo.Height
            $edge = [Math]::Min($photo.Width, $photo.Height)
            $result.status = if ($photo.Width -eq 1 -and $photo.Height -eq 1) { 'placeholder' } elseif ($edge -lt $TargetSize) { 'below-target' } else { 'eligible' }

            if ($result.status -eq 'eligible' -and $outputRoots.square) {
                $position = $CropPositions[$relative]
                $x = 0.5
                $y = 0.5
                if ($position) {
                    if ($null -ne $position.x) { $x = [double]$position.x }
                    if ($null -ne $position.y) { $y = [double]$position.y }
                }
                if ($x -lt 0 -or $x -gt 1 -or $y -lt 0 -or $y -gt 1) { throw 'Crop positions must be between 0 and 1.' }
                $cropX = [int][Math]::Round(($photo.Width - $edge) * $x)
                $cropY = [int][Math]::Round(($photo.Height - $edge) * $y)
                $target = Join-Path $outputRoots.square ([System.IO.Path]::ChangeExtension($relative, '.jpg'))
                $null = [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($target))

                $bitmap = [System.Drawing.Bitmap]::new($TargetSize, $TargetSize, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
                $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
                $stream = [System.IO.MemoryStream]::new()
                try {
                    $graphics.Clear([System.Drawing.Color]::White)
                    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
                    $graphics.DrawImage($photo, $destinationRectangle, $cropX, $cropY, $edge, $edge, [System.Drawing.GraphicsUnit]::Pixel, $attributes)
                    $bitmap.Save($stream, $codec, $parameters)
                    $bytes = $stream.ToArray()
                } finally { $stream.Dispose(); $graphics.Dispose(); $bitmap.Dispose() }

                $expected = [Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($bytes))
                if (-not (Test-Path -LiteralPath $target)) {
                    $output = [System.IO.File]::Open($target, [System.IO.FileMode]::CreateNew)
                    try { $output.Write($bytes, 0, $bytes.Length) } finally { $output.Dispose() }
                }
                if ((Get-FileHash -LiteralPath $target).Hash -ne $expected) { throw 'The square path contains different bytes.' }
                $verified = [System.Drawing.Image]::FromFile($target)
                try {
                    if ($verified.Width -ne $TargetSize -or $verified.Height -ne $TargetSize -or $verified.RawFormat.Guid -ne [System.Drawing.Imaging.ImageFormat]::Jpeg.Guid) { throw 'Export dimensions or format did not verify.' }
                } finally { $verified.Dispose() }
                $result.squarePath = $target
                $result.sha256 = $expected.ToLowerInvariant()
                $result.status = 'exported'
            }
        } catch {
            $result.status = 'error'
            $result.error = $_.Exception.Message
        } finally {
            if ($photo) { $photo.Dispose() }
        }
        [pscustomobject]$result
    }
} finally {
    $attributes.Dispose()
    $parameters.Dispose()
}
