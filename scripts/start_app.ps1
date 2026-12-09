param([ValidateSet('local','demo')][string]$Mode='local',[switch]$NoBrowser)
$ErrorActionPreference='Stop'
$backendPort=if($Mode -eq 'demo'){8001}else{8000}
$frontendPort=if($Mode -eq 'demo'){4173}else{5173}
foreach($port in @($backendPort,$frontendPort)){
    $probe=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$port)
    try{$probe.Start()}catch{throw "Loopback port $port is already occupied."}finally{$probe.Stop()}
}
function Wait-Ready($url,$id){
    for($i=0;$i -lt 45;$i++){
        if(!(Get-Process -Id $id -ErrorAction SilentlyContinue)){throw "Service exited before responding at $url"}
        try{
            $result=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 2
            if($result.StatusCode -eq 200){return}
        }catch{Start-Sleep -Milliseconds 500}
    }
    throw "Service readiness timed out at $url"
}
try{
    $backendId=& "$PSScriptRoot/start_backend.ps1" -Mode $Mode -Port $backendPort
    Wait-Ready "http://127.0.0.1:$backendPort/api/v1/health" $backendId
    $frontendId=& "$PSScriptRoot/start_frontend.ps1" -Port $frontendPort -ApiPort $backendPort
    $url="http://127.0.0.1:$frontendPort"
    Wait-Ready $url $frontendId
    Write-Output "$Mode UI $url"
    Write-Output "API docs http://127.0.0.1:$backendPort/docs"
    if(!$NoBrowser){Start-Process $url}
}catch{
    & "$PSScriptRoot/stop_app.ps1" -Mode $Mode
    throw
}
