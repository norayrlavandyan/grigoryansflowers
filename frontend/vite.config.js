import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig(({command}) => ({
  plugins:[react()],
  base: command === 'build' ? '/static/storefront/' : '/',
  server:{proxy:{'/api':'http://127.0.0.1:8000','/media':'http://127.0.0.1:8000','/admin':'http://127.0.0.1:8000','/static/admin':'http://127.0.0.1:8000','/static/shop':'http://127.0.0.1:8000'}}
}))
