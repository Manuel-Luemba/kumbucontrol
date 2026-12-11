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
