import { createApp } from 'vue'
import axios from 'axios'
import './style.css'
import App from './App.vue'

// Em desenvolvimento local fica vazio para usar o proxy do Vite (/api -> localhost:8005).
// Em producao (Vercel / Cloudflare Pages), defina VITE_API_URL com o endereco do Backend.
axios.defaults.baseURL = import.meta.env.VITE_API_URL || ''

createApp(App).mount('#app')
