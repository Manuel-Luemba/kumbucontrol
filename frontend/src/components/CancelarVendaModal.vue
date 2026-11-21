<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  isOpen: Boolean,
  venda: Object,
  loading: Boolean
})

const emit = defineEmits(['close', 'confirmar-cancelamento'])

const motivo = ref('')
const erroLocal = ref('')

watch(() => props.isOpen, (newVal) => {
  if (newVal) {
    motivo.value = ''
    erroLocal.value = ''
  }
})

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const submeterCancelamento = () => {
  if (!motivo.value.trim()) {
    erroLocal.value = 'É obrigatório indicar o motivo do cancelamento para efeitos de auditoria anti-roubo.'
    return
  }
  erroLocal.value = ''
  emit('confirmar-cancelamento', {
    vendaId: props.venda.id,
    motivo: motivo.value.trim()
  })
}
</script>

<template>
  <div v-if="isOpen && venda" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
    <div class="relative w-full max-w-md bg-slate-900 border border-rose-500/30 rounded-3xl p-6 shadow-2xl flex flex-col">
      
      <!-- Cabeçalho de Alerta -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20 flex items-center justify-center text-lg font-black">
            🚨
          </div>
          <div>
            <h3 class="text-sm font-black text-white">Cancelar Venda #{{ venda.id }}</h3>
            <p class="text-[11px] text-slate-400">Auditoria de Segurança & Estorno de Stock</p>
          </div>
        </div>
        <button 
          @click="emit('close')"
          class="w-7 h-7 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-xs font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <!-- Resumo da Venda a Cancelar -->
      <div class="mt-4 bg-slate-950 p-3.5 rounded-2xl border border-slate-800 space-y-1.5 text-xs">
        <div class="flex justify-between items-center text-slate-300">
          <span>Valor da Venda:</span>
          <span class="text-base font-black text-white">{{ formatKz(venda.total) }}</span>
        </div>
        <div class="flex justify-between text-slate-400 text-[11px]">
          <span>Forma de Pagamento:</span>
          <span class="font-bold text-slate-200">{{ venda.forma_pagamento }}</span>
        </div>
        <div class="flex justify-between text-slate-400 text-[11px]">
          <span>Data e Hora:</span>
          <span>{{ venda.data_hora }}</span>
        </div>
        <div class="pt-2 border-t border-slate-800/80">
          <span class="text-[10px] text-slate-500 font-bold uppercase tracking-wider block mb-1">Itens a reverter para o stock:</span>
          <div class="space-y-0.5 max-h-24 overflow-y-auto">
            <div v-for="it in venda.itens" :key="it.id" class="text-[11px] text-slate-300 flex justify-between">
              <span>+{{ it.quantidade }}x {{ it.nome_produto }}</span>
              <span class="text-slate-500">{{ formatKz(it.subtotal) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Aviso Anti-Roubo -->
      <div class="mt-3.5 p-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-[11px] text-amber-300 space-y-1">
        <div class="font-bold flex items-center gap-1.5 text-amber-400">
          <span>⚠️</span> Notificação Imediata ao Dono
        </div>
        <p>
          Ao confirmar o cancelamento, o stock será reposto automaticamente e um alerta com o motivo será enviado diretamente ao WhatsApp do Dono da loja.
        </p>
      </div>

      <!-- Motivo do Cancelamento -->
      <div class="mt-4">
        <label class="block text-xs font-bold text-slate-300 mb-1.5">
          Motivo do Cancelamento <span class="text-rose-400">*</span>
        </label>
        <textarea
          v-model="motivo"
          rows="3"
          placeholder="Ex: Cliente desistiu da compra / Erro de quantidade registada..."
          class="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-rose-500 transition-colors"
        ></textarea>
        <p v-if="erroLocal" class="text-[11px] text-rose-400 font-semibold mt-1">
          {{ erroLocal }}
        </p>
      </div>

      <!-- Ações -->
      <div class="mt-5 flex gap-3">
        <button 
          @click="submeterCancelamento"
          :disabled="loading"
          class="flex-1 py-3 bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-white font-black rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-lg shadow-rose-600/20 active:scale-95"
        >
          <span>❌</span> {{ loading ? 'A Cancelar...' : 'Confirmar Cancelamento' }}
        </button>
        <button 
          @click="emit('close')"
          class="px-5 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs transition-all"
        >
          Voltar
        </button>
      </div>

    </div>
  </div>
</template>
