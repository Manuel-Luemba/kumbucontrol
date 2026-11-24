// Utilitário de Efeitos Sonoros Web Audio API (Zero Dependências Externas)

let audioCtx = null

const getAudioContext = () => {
  if (!audioCtx) {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext
    if (AudioContextClass) {
      audioCtx = new AudioContextClass()
    }
  }
  if (audioCtx && audioCtx.state === 'suspended') {
    audioCtx.resume()
  }
  return audioCtx
}

export const isSomAtivo = () => {
  return localStorage.getItem('kumbu_som') !== 'false'
}

export const toggleSom = () => {
  const atual = isSomAtivo()
  localStorage.setItem('kumbu_som', atual ? 'false' : 'true')
  return !atual
}

// 1. Bip do Leitor de Código de Barras / Adição de Artigo (Curto e cristalino)
export const tocarBeepScanner = () => {
  if (!isSomAtivo()) return
  try {
    const ctx = getAudioContext()
    if (!ctx) return

    const osc = ctx.createOscillator()
    const gain = ctx.createGain()

    osc.type = 'sine'
    osc.frequency.setValueAtTime(1400, ctx.currentTime)
    osc.frequency.exponentialRampToValueAtTime(1800, ctx.currentTime + 0.04)

    gain.gain.setValueAtTime(0.12, ctx.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.05)

    osc.connect(gain)
    gain.connect(ctx.destination)

    osc.start()
    osc.stop(ctx.currentTime + 0.05)
  } catch (e) {
    // Falha silenciosa caso o browser restrinja áudio antes do primeiro clique
  }
}

// 2. Chime de Venda Concluída com Sucesso (Acorde de Caixa Registadora)
export const tocarSomSucessoVenda = () => {
  if (!isSomAtivo()) return
  try {
    const ctx = getAudioContext()
    if (!ctx) return

    // Notas de acorde C Maior: C5 (523Hz), E5 (659Hz), G5 (784Hz), C6 (1046Hz)
    const notas = [523.25, 659.25, 783.99, 1046.50]
    
    notas.forEach((freq, idx) => {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()

      osc.type = 'triangle'
      osc.frequency.value = freq

      const tempoInicio = ctx.currentTime + (idx * 0.07)
      const tempoFim = tempoInicio + 0.28

      gain.gain.setValueAtTime(0.15, tempoInicio)
      gain.gain.exponentialRampToValueAtTime(0.001, tempoFim)

      osc.connect(gain)
      gain.connect(ctx.destination)

      osc.start(tempoInicio)
      osc.stop(tempoFim)
    })
  } catch (e) {}
}

// 3. Som de Aviso / Erro (Tom baixo de alerta)
export const tocarSomErro = () => {
  if (!isSomAtivo()) return
  try {
    const ctx = getAudioContext()
    if (!ctx) return

    const osc = ctx.createOscillator()
    const gain = ctx.createGain()

    osc.type = 'sawtooth'
    osc.frequency.setValueAtTime(220, ctx.currentTime)
    osc.frequency.linearRampToValueAtTime(180, ctx.currentTime + 0.15)

    gain.gain.setValueAtTime(0.15, ctx.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18)

    osc.connect(gain)
    gain.connect(ctx.destination)

    osc.start()
    osc.stop(ctx.currentTime + 0.18)
  } catch (e) {}
}
