import { defineConfig } from '@playwright/test'

const baseURL = process.env.GRIDEH_PUBLIC_URL
if (!baseURL?.startsWith('https://')) throw new Error('Set GRIDEH_PUBLIC_URL to an HTTPS origin')
const local = new URL(baseURL).hostname === '127.0.0.1'
const evidence = local ? '../artifacts/results/day6/testing' : '../artifacts/results/day6/deployment'

export default defineConfig({
  testDir: './public-e2e',
  workers: 1,
  timeout: 90000,
  outputDir: evidence + '/browser-output',
  reporter: [['list'], ['json', {outputFile:evidence + '/browser.json'}]],
  use: {
    baseURL,
    ignoreHTTPSErrors: local,
    launchOptions: process.env.GRIDEH_BROWSER_PATH
      ? {executablePath:process.env.GRIDEH_BROWSER_PATH} : {},
  },
})
