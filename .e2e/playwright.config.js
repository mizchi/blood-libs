import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:18765'
export default defineConfig({
  use: { baseURL, locale: 'ja-JP', viewport: { width: 1280, height: 768 } },
  webServer: {
    command: 'python3 -m http.server 18765 --bind 127.0.0.1 --directory ../web',
    url: baseURL,
    stdout: 'ignore',
    stderr: 'ignore',
  },
})
