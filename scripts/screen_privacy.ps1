# Run from the workspace root with Windows PowerShell. OCR text stays in memory.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } |
    Select-Object -First 1
function Await($operation, [Type]$type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($operation))
    $task.GetAwaiter().GetResult()
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage(
    [Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime]::new('en-US'))
if (!$engine) { throw 'Windows en-US OCR unavailable' }

$root = (Resolve-Path -LiteralPath 'data/raw/New folder (6)').Path
$inventory = 'data/interim/image_inventory.csv'
$out = 'data/interim/privacy_screen.csv'
$temp = "$out.tmp"
$fingerprint = (Get-FileHash -LiteralPath $inventory -Algorithm SHA256).Hash.ToLowerInvariant()
$seen = [Collections.Generic.HashSet[string]]::new()
$clock = [Diagnostics.Stopwatch]::StartNew()
$writer = [IO.StreamWriter]::new((Join-Path $PWD $temp), $false)
try {
    $writer.WriteLine('pixel_hash,flag,inventory_sha256')
    foreach ($row in (Import-Csv -LiteralPath $inventory)) {
        if ($row.status -ne 'valid' -or !$seen.Add($row.pixel_hash)) { continue }
        $path = [IO.Path]::GetFullPath((Join-Path $root $row.path))
        if (!$path.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Inventory path escapes raw root'
        }
        $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
        $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        try {
            $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
            $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            try {
                $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
                $flag = 'clear'
                if ($result.Text -match '(?i)\b(patient|accession|mrn|dob|birth)\b|\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b') {
                    $flag = 'possible_identifier'
                } elseif ($result.Text -match '[\p{L}\p{N}]') {
                    $flag = 'text_candidate'
                }
                $writer.WriteLine("$($row.pixel_hash),$flag,$fingerprint")
            } finally { $bitmap.Dispose() }
        } finally { $stream.Dispose() }
    }
} finally { $writer.Dispose() }
Move-Item -LiteralPath $temp -Destination $out -Force
Write-Output "Screened groups: $($seen.Count); elapsed seconds: $($clock.Elapsed.TotalSeconds)"
