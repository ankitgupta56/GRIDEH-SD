param([ValidateSet('local','demo')][string]$Mode='local',[int]$Port=8000)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$env:GRIDEH_APP_MODE=$Mode
if ($Mode -eq 'local') {
    $localEnvironment=Join-Path $root '.env'
    if (Test-Path -LiteralPath $localEnvironment -PathType Leaf) {
        foreach ($line in Get-Content -LiteralPath $localEnvironment) {
            if ($line -match '^\s*(GEMINI_API_KEY|GRIDEH_GEMINI_MODEL)\s*=\s*(\S+)\s*$') {
                $name=$Matches[1]
                $value=$Matches[2]
                if (![Environment]::GetEnvironmentVariable($name,'Process')) {
                    [Environment]::SetEnvironmentVariable($name,$value,'Process')
                }
            }
        }
    }
} else {
    Remove-Item Env:GEMINI_API_KEY,Env:GRIDEH_GEMINI_MODEL -ErrorAction SilentlyContinue
}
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
