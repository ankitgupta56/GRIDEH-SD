# Windows local setup

Use the existing research virtual environment and Node.js 24. Install the API
dependencies and the frontend lock from the project root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-api.txt
Push-Location frontend
npm.cmd ci
Pop-Location
.\scripts\start_app.ps1 -Mode local
```

Run the PowerShell script as `.\scripts\start_app.ps1 -Mode local`. If the
local script policy prevents running a repository script, use the same
PowerShell process invocation exercised by verification:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start_app.ps1 -Mode local
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop_app.ps1 -Mode local
```

To select synthetic demo use Mode demo for both commands. Pass NoBrowser to
start without opening a browser. Local uses http://127.0.0.1:5173 with API
on port 8000. Demo uses http://127.0.0.1:4173 with API on port 8001. The
launchers are loopback-only, reject occupied ports, and stop only verified
owned process trees. Logs and PID markers are ignored local runtime files.
