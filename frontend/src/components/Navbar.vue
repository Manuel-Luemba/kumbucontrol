<script setup>
import { computed } from 'vue'

const props = defineProps({
  currentTab: String,
  caixaStatus: Object,
  totalItensCarrinho: Number
})

const emit = defineEmits(['change-tab', 'open-fecho', 'open-sangria'])

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}
</script>

<template>
  <header class="bg-slate-900 border-b border-slate-800 sticky top-0 z-30 shadow-md">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between gap-2 flex-wrap">
      
      <!-- Logo & Loja -->
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center font-black text-xl text-slate-950 shadow-lg shadow-emerald-500/20">
          K
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-base sm:text-lg font-black tracking-tight text-white">KumbuControl</h1>
            <span class="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              AO
            </span>
          </div>
          <p class="text-[11px] sm:text-xs text-slate-400 flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full" :class="caixaStatus?.aberto ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'"></span>
            {{ caixaStatus?.aberto ? 'Caixa Aberto #' + caixaStatus.sessao?.id : 'Caixa Encerrado' }}
            <span v-if="caixaStatus?.aberto && caixaStatus.sessao?.total_sangrias" class="text-amber-400 font-bold ml-1">
              (💸 {{ formatKz(caixaStatus.sessao.total_sangrias) }} saídos)
            </span>
          </p>
        </div>
      </div>

      <!-- Abas de Navegação -->
      <nav class="flex items-center gap-1 sm:gap-1.5 bg-slate-950 p-1 rounded-xl border border-slate-800">
        <button 
          @click="emit('change-tab', 'pos')"
          class="px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5"
          :class="currentTab === 'pos' ? 'bg-emerald-500 text-slate-950 shadow-sm font-bold' : 'text-slate-400 hover:text-white'"
        >
          🛒 Balcão / POS
        </button>

        <button 
          @click="emit('change-tab', 'vendas')"
          class="px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5"
          :class="currentTab === 'vendas' ? 'bg-blue-600 text-white shadow-sm font-bold' : 'text-slate-400 hover:text-white'"
        >
          📜 Vendas & Talões
        </button>

        <button 
          @click="emit('change-tab', 'dashboard')"
          class="px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5"
          :class="currentTab === 'dashboard' ? 'bg-emerald-500 text-slate-950 shadow-sm font-bold' : 'text-slate-400 hover:text-white'"
        >
          📊 Dono & Auditoria
        </button>
      </nav>

      <!-- Botões de Ação Rápida de Caixa -->
      <div class="flex items-center gap-2">
        <button
          v-if="caixaStatus?.aberto"
          @click="emit('open-sangria')"
          class="px-3 py-2 rounded-xl bg-amber-500/10 hover:bg-amber-500 text-amber-400 hover:text-slate-950 border border-amber-500/30 font-bold text-xs transition-all flex items-center gap-1 shadow-sm active:scale-95"
          title="Registar saída ou despesa de dinheiro do caixa"
        >
          💸 Sangria
        </button>

        <button
          v-if="caixaStatus?.aberto"
          @click="emit('open-fecho')"
          class="px-3 py-2 rounded-xl bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white border border-rose-500/30 font-bold text-xs transition-all flex items-center gap-1 shadow-sm active:scale-95"
          title="Encerrar o turno com conferência cega"
        >
          🔒 Fecho Cego
        </button>
      </div>

    </div>
  </header>
</template>
