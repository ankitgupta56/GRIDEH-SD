import js from '@eslint/js'
import tseslint from 'typescript-eslint'

export default tseslint.config(js.configs.recommended, ...tseslint.configs.recommended, {
  files: ['src/**/*.{ts,tsx}'],
  languageOptions: { globals: {
    window: 'readonly', document: 'readonly', localStorage: 'readonly', URL: 'readonly',
    Blob: 'readonly', File: 'readonly', FormData: 'readonly', fetch: 'readonly',
    RequestInit: 'readonly', AbortSignal: 'readonly', TextEncoder: 'readonly',
    HTMLDivElement: 'readonly', HTMLInputElement: 'readonly',
  } },
})
