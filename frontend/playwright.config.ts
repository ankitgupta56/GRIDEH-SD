import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  outputDir: process.env.GRIDEH_BROWSER_RESULTS
    ? process.env.GRIDEH_BROWSER_RESULTS + '/browser-output'
    : '../artifacts/results/day5/completion/browser-output',
  reporter: [['list'], ['json', { outputFile: process.env.GRIDEH_BROWSER_RESULTS
    ? process.env.GRIDEH_BROWSER_RESULTS + '/browser-report.json'
    : '../artifacts/results/day5/completion/browser-report.json' }]],
  workers: 1,
  timeout: 60000,
  use: {
    baseURL: 'http://127.0.0.1:5173',
    browserName: 'chromium',
    ...(process.env.GRIDEH_BROWSER_PATH ? { launchOptions: { executablePath: process.env.GRIDEH_BROWSER_PATH } } : {}),
  },
  webServer: [
    {command: '".venv\\Scripts\\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log',cwd:'..',url:'http://127.0.0.1:8000/api/v1/health',env:{GRIDEH_APP_MODE:'local'},timeout:60000},
    {command:'npm.cmd run dev -- --port 5173',url:'http://127.0.0.1:5173',timeout:60000},
    {command: '".venv\\Scripts\\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --no-access-log',cwd:'..',url:'http://127.0.0.1:8001/api/v1/health',env:{GRIDEH_APP_MODE:'demo'},timeout:60000},
    {command:'npm.cmd run dev -- --port 4173',url:'http://127.0.0.1:4173',env:{GRIDEH_API_TARGET:'http://127.0.0.1:8001'},timeout:60000},
  ],
})
