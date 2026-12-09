param([int]$Port=5173,[int]$ApiPort=8000)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$frontend=Join-Path $root 'frontend'
$vite=Join-Path $frontend 'node_modules/vite/bin/vite.js'
$logs=Join-Path $root 'artifacts/results/day5/runtime'
New-Item -ItemType Directory -Path $logs -Force | Out-Null
$env:GRIDEH_API_TARGET="http://127.0.0.1:$ApiPort"
$startup=@{
    FilePath=(Get-Command node.exe).Source; WorkingDirectory=$frontend
    ArgumentList=@(('"' + $vite + '"'),'--host','127.0.0.1','--port',"$Port",'--strictPort')
    RedirectStandardOutput=(Join-Path $logs "frontend-$Port.log")
    RedirectStandardError=(Join-Path $logs "frontend-$Port.error.log")
    WindowStyle='Hidden'; PassThru=$true
}
$process=Start-Process @startup
$process.Id | Set-Content -LiteralPath (Join-Path $logs "frontend-$Port.pid")
$process.Id
