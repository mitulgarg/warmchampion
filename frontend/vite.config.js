import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// The React app fetches from the FastAPI backend during development.
// Vite proxies /api -> http://localhost:8000 so there are no CORS issues.
export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        proxy: {
            '/api': 'http://localhost:8000',
        },
    },
});
