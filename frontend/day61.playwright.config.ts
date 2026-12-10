import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir:'./day61-e2e',
  workers:1,
  outputDir:'../artifacts/results/day61/browser-mock-output',
  reporter:[['list'],['json',{outputFile:'../artifacts/results/day61/browser-mock.json'}]],
  use:{
    baseURL:'http://127.0.0.1:5179',
    launchOptions:process.env.GRIDEH_BROWSER_PATH
      ? {executablePath:process.env.GRIDEH_BROWSER_PATH} : {},
  },
  webServer:{
    command:'npm run dev -- --host 127.0.0.1 --port 5179 --strictPort',
    url:'http://127.0.0.1:5179',
  },
})
