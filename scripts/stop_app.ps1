param([ValidateSet('local','demo')][string]$Mode='local')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$backendPort=if($Mode -eq 'demo'){8001}else{8000}
$frontendPort=if($Mode -eq 'demo'){4173}else{5173}
$logs=Join-Path $root 'artifacts/results/day5/runtime'
foreach($tag in @("frontend-$frontendPort","backend-$backendPort")){
    $file=Join-Path $logs "$tag.pid"
    if(!(Test-Path -LiteralPath $file)){continue}
    $saved=(Get-Content -Raw -LiteralPath $file).Trim()
    if($saved -notmatch '^\d+$'){throw "Invalid saved process ID for $tag"}
    $running=Get-CimInstance Win32_Process -Filter "ProcessId = $saved"
    if($running){
        $command=$running.CommandLine
        $owned=if($tag.StartsWith('backend')){
            $command.Contains((Join-Path $root '.venv\Scripts\python.exe')) -and
              $command -match "uvicorn backend\.main:app --host 127\.0\.0\.1 --port $backendPort\b"
        } else {
            $command.Contains((Join-Path $root 'frontend\node_modules\vite\bin\vite.js')) -and
              $command -match "--host 127\.0\.0\.1 --port $frontendPort\b"
        }
        if(!$owned){throw "Refusing to stop unrelated process $saved"}
        & taskkill.exe /PID $saved /T /F | Out-Null
        if($LASTEXITCODE -ne 0){throw "Unable to stop owned process tree $saved"}
        Write-Output "Stopped $tag ($saved)"
    }
    Remove-Item -LiteralPath $file
}
