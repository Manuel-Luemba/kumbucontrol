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

// Interceptor para redirecionar para o login se a sessão expirar ou token for inválido
axios.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('kumbu_token')
      localStorage.removeItem('kumbu_user')
      window.dispatchEvent(new Event('kumbu_auth_expired'))
    }
    return Promise.reject(error)
  }
)

createApp(App).mount('#app')
