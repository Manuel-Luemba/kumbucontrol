import { reactive } from 'vue'

export const toastState = reactive({
  items: []
})

let nextId = 1

export function showToast(message, type = 'info', duration = 3800) {
  const id = nextId++
  toastState.items.push({ id, message, type })
  if (duration > 0) {
    setTimeout(() => {
      removeToast(id)
    }, duration)
  }
}

export function removeToast(id) {
  const idx = toastState.items.findIndex(t => t.id === id)
  if (idx !== -1) toastState.items.splice(idx, 1)
}

export const toast = {
  success: (msg, duration = 3800) => showToast(msg, 'success', duration),
  error: (msg, duration = 5000) => showToast(msg, 'error', duration),
  warning: (msg, duration = 4500) => showToast(msg, 'warning', duration),
  info: (msg, duration = 3500) => showToast(msg, 'info', duration)
}

/**
 * Comprime uma imagem escolhida no telemóvel/PC para Base64 leve (JPEG 480px)
 * Ideal para funcionar no POS e no Catálogo Online sem precisar de servidor S3.
 */
export function comprimirImagemParaBase64(file, maxDim = 480, quality = 0.76) {
  return new Promise((resolve, reject) => {
    if (!file || !file.type.startsWith('image/')) {
      reject(new Error('Selecione um ficheiro de imagem válido (JPG, PNG ou WebP).'))
      return
    }
    const reader = new FileReader()
    reader.onload = (e) => {
      const img = new Image()
      img.onload = () => {
        let { width, height } = img
        if (width > maxDim || height > maxDim) {
          if (width > height) {
            height = Math.round((height * maxDim) / width)
            width = maxDim
          } else {
            width = Math.round((width * maxDim) / height)
            height = maxDim
          }
        }
        const canvas = document.createElement('canvas')
        canvas.width = width
        canvas.height = height
        const ctx = canvas.getContext('2d')
        ctx.drawImage(img, 0, 0, width, height)
        resolve(canvas.toDataURL('image/jpeg', quality))
      }
      img.onerror = () => reject(new Error('Não foi possível processar a imagem.'))
      img.src = e.target.result
    }
    reader.onerror = () => reject(new Error('Erro ao ler o ficheiro.'))
    reader.readAsDataURL(file)
  })
}

/**
 * Converte um vídeo curto (até maxMB, padrão 4MB) do telemóvel/PC para DataURL.
 * Para vídeos maiores, recomenda-se colar o link do Instagram Reels, TikTok ou YouTube Shorts.
 */
export function lerVideoParaBase64(file, maxMB = 4) {
  return new Promise((resolve, reject) => {
    if (!file || !file.type.startsWith('video/')) {
      reject(new Error('Selecione um ficheiro de vídeo válido (MP4, WebM ou MOV).'))
      return
    }
    const maxBytes = maxMB * 1024 * 1024
    if (file.size > maxBytes) {
      reject(new Error(`O vídeo tem ${(file.size / (1024 * 1024)).toFixed(1)} MB (máximo ${maxMB} MB para upload direto). Dica: publique no Instagram Reels, TikTok ou YouTube Shorts e cole o link!`))
      return
    }
    const reader = new FileReader()
    reader.onload = (e) => resolve(e.target.result)
    reader.onerror = () => reject(new Error('Erro ao ler o ficheiro de vídeo.'))
    reader.readAsDataURL(file)
  })
}

/**
 * Identifica o tipo de vídeo (nativo MP4/DataURL, YouTube/Shorts, Instagram Reels, TikTok ou externo)
 * e devolve o URL pronto para reproduzir.
 */
export function analisarVideoUrl(url) {
  if (!url) return null
  const u = url.trim()
  if (u.startsWith('data:video/') || /\.(mp4|webm|ogg|mov)(\?.*)?$/i.test(u)) {
    return { tipo: 'native', src: u }
  }
  // YouTube / YouTube Shorts
  const ytMatch = u.match(/(?:youtube\.com\/(?:watch\?v=|shorts\/|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{6,})/i)
  if (ytMatch && ytMatch[1]) {
    return { tipo: 'iframe', plataforma: 'YouTube', src: `https://www.youtube.com/embed/${ytMatch[1]}?autoplay=1&rel=0`, original: u }
  }
  // Instagram Reels / Posts
  const igMatch = u.match(/instagram\.com\/(?:reel|p|tv)\/([A-Za-z0-9_-]+)/i)
  if (igMatch && igMatch[1]) {
    return { tipo: 'iframe', plataforma: 'Instagram', src: `https://www.instagram.com/p/${igMatch[1]}/embed/`, original: u }
  }
  // TikTok
  const ttMatch = u.match(/tiktok\.com\/.*\/video\/(\d+)/i)
  if (ttMatch && ttMatch[1]) {
    return { tipo: 'iframe', plataforma: 'TikTok', src: `https://www.tiktok.com/embed/v2/${ttMatch[1]}`, original: u }
  }
  return { tipo: 'external', plataforma: 'Link Externo', src: u, original: u }
}
