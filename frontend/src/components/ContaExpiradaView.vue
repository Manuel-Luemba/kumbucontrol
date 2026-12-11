<script setup>
const props = defineProps({
  empresaNome: String,
  mensagem: String,
  codigo: String, // 'CONTA_EXPIRADA' | 'CONTA_SUSPENSA'
  whatsappSuporte: {
    type: String,
    default: '244935145471'
  }
})

const emit = defineEmits(['voltar-login'])

const abrirWhatsAppSuporte = () => {
  const texto = `Olá Equipa KumbuControl! A conta da loja *${props.empresaNome || 'minha loja'}* precisa de renovação/reativação. Podem ajudar-me a ativar o plano mensal?`
  window.open(`https://wa.me/${props.whatsappSuporte}?text=${encodeURIComponent(texto)}`, '_blank')
}
</script>

<template>
  <div class="min-h-screen bg-slate-950 flex items-center justify-center p-4">
    <div class="max-w-md w-full bg-slate-900 border border-slate-800 rounded-3xl p-8 shadow-2xl text-center space-y-5">
      <div class="w-16 h-16 mx-auto rounded-2xl bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-3xl">
        {{ codigo === 'CONTA_EXPIRADA' ? '⏳' : '🔒' }}
      </div>

      <div class="space-y-2">
        <span class="text-[10px] font-black uppercase tracking-widest px-3 py-1 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20">
          {{ codigo === 'CONTA_EXPIRADA' ? 'Período de Teste Concluído' : 'Conta Temporariamente Suspensa' }}
        </span>
        <h1 class="text-xl font-black text-white pt-1">
          {{ empresaNome || 'A Sua Loja' }}
        </h1>
        <p class="text-xs text-slate-300 leading-relaxed">
          {{ mensagem || 'O acesso desta loja precisa de renovação de assinatura para continuar a registar vendas e controlar o caixa.' }}
        </p>
      </div>

      <div class="bg-slate-950 border border-slate-800 rounded-2xl p-4 text-left text-xs space-y-1.5 text-slate-400">
        <div class="font-bold text-emerald-400">✓ Os teus dados estão 100% seguros</div>
        <p>Todos os produtos, histórico de vendas, relatórios e stock permanecem intactos. Assim que o plano for renovado, o acesso é reaberto em menos de 1 minuto.</p>
      </div>

      <div class="space-y-2.5 pt-2">
        <button
          @click="abrirWhatsAppSuporte"
          class="w-full py-3.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-2xl text-xs shadow-lg shadow-emerald-500/25 flex items-center justify-center gap-2 active:scale-95 transition-all"
        >
          <span>💬</span> Renovar Agora via WhatsApp
        </button>

        <button
          @click="emit('voltar-login')"
          class="w-full py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs transition-all"
        >
          ← Voltar ao Ecrã de Login
        </button>
      </div>
    </div>
  </div>
</template>
