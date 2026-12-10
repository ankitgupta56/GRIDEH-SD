import { defineConfig } from '@playwright/test'

const baseURL = process.env.GRIDEH_PUBLIC_URL
if (!baseURL?.startsWith('https://')) throw new Error('Set GRIDEH_PUBLIC_URL to an HTTPS origin')

export default defineConfig({
  testDir: './public-e2e',
  workers: 1,
  timeout: 90000,
  outputDir: '../artifacts/results/day6/testing/browser-output',
  reporter: [['list'], ['json', {outputFile:'../artifacts/results/day6/testing/browser.json'}]],
  use: {
    baseURL,
    ignoreHTTPSErrors: new URL(baseURL).hostname === '127.0.0.1',
    launchOptions: process.env.GRIDEH_BROWSER_PATH
      ? {executablePath:process.env.GRIDEH_BROWSER_PATH} : {},
  },
})
