import { createApp } from 'vue'
import axios from 'axios'
import './style.css'
import App from './App.vue'

// BaseURL do Backend (Render em produção, proxy em desenvolvimento local)
axios.defaults.baseURL = import.meta.env.VITE_API_URL || ''

// Interceptor para injetar automaticamente o Token JWT em todas as chamadas
axios.interceptors.request.use((config) => {
  const token = localStorage.getItem('kumbu_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
}, (error) => {
  return Promise.reject(error)
})

// Interceptor para redirecionar para o login se a sessão expirar ou for iniciada noutro dispositivo
axios.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      const tinhaToken = Boolean(localStorage.getItem('kumbu_token'))
      const reqUrl = error.config?.url || ''
      if (tinhaToken && !reqUrl.includes('/api/auth/login')) {
        sessionStorage.setItem(
          'kumbu_logout_reason',
          'A sua sessão foi encerrada porque esta conta foi aberta noutro dispositivo (ou expirou). Cada utilizador só pode estar ativo num dispositivo de cada vez.'
        )
        localStorage.removeItem('kumbu_token')
        localStorage.removeItem('kumbu_user')
        window.dispatchEvent(new Event('kumbu_auth_expired'))
      }
    }
    return Promise.reject(error)
  }
)

createApp(App).mount('#app')
