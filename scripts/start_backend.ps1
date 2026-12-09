param([ValidateSet('local','demo')][string]$Mode='local',[int]$Port=8000)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$env:GRIDEH_APP_MODE=$Mode
$env:GRIDEH_ORIGINS="http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173"
$logs=Join-Path $root 'artifacts/results/day5/runtime'
New-Item -ItemType Directory -Path $logs -Force | Out-Null
$startup=@{
    FilePath=(Join-Path $root '.venv/Scripts/python.exe'); WorkingDirectory=$root
    ArgumentList=@('-m','uvicorn','backend.main:app','--host','127.0.0.1','--port',"$Port",'--no-access-log')
    RedirectStandardOutput=(Join-Path $logs "backend-$Port.log")
    RedirectStandardError=(Join-Path $logs "backend-$Port.error.log")
    WindowStyle='Hidden'; PassThru=$true
}
$process=Start-Process @startup
$process.Id | Set-Content -LiteralPath (Join-Path $logs "backend-$Port.pid")
$process.Id
