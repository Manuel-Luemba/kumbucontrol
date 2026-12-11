<script setup>
import { ref, watch, onUnmounted } from 'vue'

const props = defineProps({
  isOpen: Boolean
})

const emit = defineEmits(['close', 'codigo-lido'])

const videoRef = ref(null)
const erro = ref('')
const statusTexto = ref('A iniciar câmara...')
let stream = null
let rafId = null
let detector = null

const pararCamara = () => {
  if (rafId) cancelAnimationFrame(rafId)
  rafId = null
  if (stream) {
    stream.getTracks().forEach(t => t.stop())
    stream = null
  }
}

const iniciarCamara = async () => {
  erro.value = ''
  statusTexto.value = 'A abrir câmara traseira...'

  if (!('BarcodeDetector' in window)) {
    erro.value = 'O seu navegador não suporta leitura nativa por câmara (use Chrome ou Edge no Android/PC, ou ligue um leitor USB).'
    return
  }

  try {
    detector = new window.BarcodeDetector({
      formats: ['ean_13', 'ean_8', 'code_128', 'code_39', 'qr_code', 'upc_a', 'upc_e']
    })
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' } },
      audio: false
    })
    if (videoRef.value) {
      videoRef.value.srcObject = stream
      await videoRef.value.play()
      statusTexto.value = 'Aponte a câmara para o código de barras do produto...'
      escanearLoop()
    }
  } catch (err) {
    erro.value = 'Não foi possível aceder à câmara. Verifique as permissões do navegador.'
  }
}

const escanearLoop = async () => {
  if (!videoRef.value || !detector || !stream) return
  try {
    const barcodes = await detector.detect(videoRef.value)
    if (barcodes && barcodes.length > 0) {
      const codigo = barcodes[0].rawValue
      pararCamara()
      emit('codigo-lido', codigo)
      emit('close')
      return
    }
  } catch (e) {
    // continua loop
  }
  rafId = requestAnimationFrame(escanearLoop)
}

watch(() => props.isOpen, (aberto) => {
  if (aberto) {
    setTimeout(iniciarCamara, 120)
  } else {
    pararCamara()
  }
})

onUnmounted(pararCamara)
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 bg-slate-950/90 backdrop-blur-sm flex items-center justify-center p-4">
    <div class="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-md p-5 shadow-2xl space-y-4">
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2">
          <span class="text-lg">📷</span>
          <div>
            <h3 class="text-sm font-black text-white">Leitor de Código de Barras</h3>
            <p class="text-[11px] text-slate-400">Use a câmara do telemóvel ou computador</p>
          </div>
        </div>
        <button @click="emit('close')" class="w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold text-xs">✕</button>
      </div>

      <div v-if="erro" class="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs font-semibold leading-relaxed">
        ⚠️ {{ erro }}
      </div>

      <div v-else class="relative rounded-2xl overflow-hidden bg-black aspect-video border border-slate-700 flex items-center justify-center">
        <video ref="videoRef" playsinline muted class="w-full h-full object-cover"></video>
        <div class="absolute inset-x-8 top-1/2 -translate-y-1/2 h-0.5 bg-emerald-400 shadow-[0_0_12px_#34d399] animate-pulse"></div>
        <div class="absolute inset-6 border-2 border-emerald-400/50 rounded-xl pointer-events-none"></div>
      </div>

      <p class="text-center text-xs text-slate-400 font-medium">{{ statusTexto }}</p>
    </div>
  </div>
</template>
