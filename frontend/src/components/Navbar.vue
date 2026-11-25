<script setup>
import { ref, computed, onMounted } from 'vue'
import { isSomAtivo, toggleSom } from '../utils/audio'

const props = defineProps({
  currentTab: String,
  caixaStatus: Object,
  usuarioLogado: Object,
  totalItensCarrinho: Number
})

const emit = defineEmits(['change-tab', 'open-fecho', 'open-sangria', 'logout'])

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const isDono = computed(() => {
  return props.usuarioLogado?.cargo === 'DONO'
})

// Controlos de Som e Ecrã Inteiro (Modo Quiosque)
const somLigado = ref(isSomAtivo())
const isFullscreen = ref(false)

const alternarSom = () => {
  somLigado.value = toggleSom()
}

const alternarFullscreen = () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen().catch(() => {})
    isFullscreen.value = true
  } else {
    document.exitFullscreen().catch(() => {})
    isFullscreen.value = false
  }
}

onMounted(() => {
  document.addEventListener('fullscreenchange', () => {
    isFullscreen.value = !!document.fullscreenElement
  })
})
</script>

<template>
  <header class="bg-slate-900 border-b border-slate-800 sticky top-0 z-30 shadow-md">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between gap-2 flex-wrap">
      
      <!-- Logo & Loja do Utilizador -->
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center font-black text-xl text-slate-950 shadow-lg shadow-emerald-500/20">
          K
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-base sm:text-lg font-black tracking-tight text-white">
              {{ usuarioLogado?.empresa_nome || 'KumbuControl' }}
            </h1>
            <span class="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              {{ usuarioLogado?.plano || 'AO' }}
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

      <!-- Abas de Navegação (Com Controlo de Acesso por Cargo) -->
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

        <!-- Aba de Dono: Apenas visível para DONO da loja -->
        <button 
          v-if="isDono"
          @click="emit('change-tab', 'dashboard')"
          class="px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5"
          :class="currentTab === 'dashboard' ? 'bg-emerald-500 text-slate-950 shadow-sm font-bold' : 'text-slate-400 hover:text-white'"
        >
          📊 Dono & Auditoria
        </button>

        <!-- Aba de SuperAdmin SaaS: Apenas visível para o Administrador da Plataforma (Manuel) -->
        <button 
          v-if="usuarioLogado?.is_superuser"
          @click="emit('change-tab', 'saas')"
          class="px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5"
          :class="currentTab === 'saas' ? 'bg-purple-600 text-white shadow-sm font-bold' : 'text-purple-400 hover:text-purple-300'"
        >
          🏢 Gestão SaaS / Lojas
        </button>
      </nav>

      <!-- Botões de Ação Rápida de Caixa & Perfil do Utilizador -->
      <div class="flex items-center gap-2">
        <button
          v-if="caixaStatus?.aberto"
          @click="emit('open-sangria')"
          class="px-3 py-1.5 rounded-xl bg-amber-500/10 hover:bg-amber-500 text-amber-400 hover:text-slate-950 border border-amber-500/30 font-bold text-xs transition-all flex items-center gap-1 shadow-sm active:scale-95"
          title="Registar saída ou despesa de dinheiro do caixa"
        >
          💸 Saída de Caixa
        </button>

        <button
          v-if="caixaStatus?.aberto"
          @click="emit('open-fecho')"
          class="px-3 py-1.5 rounded-xl bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white border border-rose-500/30 font-bold text-xs transition-all flex items-center gap-1 shadow-sm active:scale-95"
          title="Encerrar o turno com conferência cega"
        >
          🔒 Fecho Cego
        </button>

        <!-- Botões de Utilidade: Som & Ecrã Inteiro -->
        <button
          @click="alternarSom"
          class="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 flex items-center justify-center text-xs transition-all active:scale-95"
          :title="somLigado ? 'Som ligado (bip do leitor e notificações). Clique para silenciar' : 'Som silenciado. Clique para ativar'"
        >
          {{ somLigado ? '🔊' : '🔇' }}
        </button>

        <button
          @click="alternarFullscreen"
          class="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 flex items-center justify-center text-xs font-bold transition-all active:scale-95"
          :title="isFullscreen ? 'Sair do Modo Ecrã Inteiro' : 'Modo Quiosque / Ecrã Inteiro'"
        >
          {{ isFullscreen ? '🗗' : '⛶' }}
        </button>

        <!-- Utilizador e Logout -->
        <div class="flex items-center gap-2 pl-2 border-l border-slate-800">
          <div class="hidden sm:block text-right">
            <div class="text-xs font-black text-white leading-tight">
              {{ usuarioLogado?.first_name }}
            </div>
            <div class="text-[10px] text-slate-400 font-semibold leading-tight">
              {{ isDono ? '👑 Dono' : '💼 Caixa' }}
            </div>
          </div>

          <button
            @click="emit('logout')"
            class="w-8 h-8 rounded-xl bg-slate-800 hover:bg-rose-500/20 text-slate-400 hover:text-rose-400 border border-slate-700 flex items-center justify-center text-xs font-bold transition-all"
            title="Terminar Sessão"
          >
            🚪
          </button>
        </div>

      </div>

    </div>
  </header>
</template>
