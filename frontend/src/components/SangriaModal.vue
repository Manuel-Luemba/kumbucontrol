<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  isOpen: Boolean,
  loading: Boolean
})

const emit = defineEmits(['close', 'confirmar-sangria'])

const valor = ref(null)
const motivo = ref('')
const erro = ref('')

const motivosRapidos = [
  'Compra de Gelo',
  'Descarga de Camião / Carregadores',
  'Entrega de Dinheiro ao Dono',
  'Despesa Urgente de Balcão',
  'Alimentação / Água da Equipa'
]

watch(() => props.isOpen, (newVal) => {
  if (newVal) {
    valor.value = null
    motivo.value = ''
    erro.value = ''
  }
})

const selecionarMotivoRapido = (m) => {
  motivo.value = m
}

const submeterSangria = () => {
  if (!valor.value || Number(valor.value) <= 0) {
    erro.value = 'Informe um valor válido maior que 0 Kz.'
    return
  }
  if (!motivo.value.trim()) {
    erro.value = 'Informe o motivo ou destino do dinheiro retirado.'
    return
  }
  erro.value = ''
  emit('confirmar-sangria', {
    valor: Number(valor.value),
    motivo: motivo.value.trim()
  })
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
    <div class="relative w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col">
      
      <!-- Cabeçalho -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20 flex items-center justify-center text-lg font-black">
            💸
          </div>
          <div>
            <h3 class="text-sm font-black text-white">Registar Saída de Caixa (Despesa / Retirada)</h3>
            <p class="text-[11px] text-slate-400">Despesas de balcão e saídas autorizadas de dinheiro</p>
          </div>
        </div>
        <button 
          @click="emit('close')"
          class="w-7 h-7 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-xs font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <div class="mt-4 space-y-4">
        
        <!-- Valor a Retirar -->
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">
            Valor a Retirar da Gaveta (Kz) <span class="text-rose-400">*</span>
          </label>
          <div class="relative">
            <input 
              type="number" 
              v-model="valor" 
              placeholder="Ex: 5000"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-lg font-bold text-white focus:outline-none focus:border-amber-500"
            />
            <span class="absolute right-4 top-3.5 text-xs text-slate-500 font-bold">KZ</span>
          </div>
        </div>

        <!-- Atalhos de Motivos Comuns em Angola -->
        <div>
          <label class="block text-xs font-bold text-slate-400 mb-2">
            Motivos Frequentes:
          </label>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="m in motivosRapidos"
              :key="m"
              type="button"
              @click="selecionarMotivoRapido(m)"
              class="px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-all"
              :class="motivo === m 
                ? 'bg-amber-500/20 border-amber-500 text-amber-300' 
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white hover:border-slate-700'"
            >
              {{ m }}
            </button>
          </div>
        </div>

        <!-- Campo de Motivo Personalizado -->
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">
            Justificativo / Descrição Detalhada <span class="text-rose-400">*</span>
          </label>
          <input 
            type="text"
            v-model="motivo"
            placeholder="Ex: Pagamento de 2 barras de gelo para arrefecer cuca"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-amber-500"
          />
        </div>

        <!-- Explicação Anti-Roubo -->
        <div class="p-3 bg-amber-500/10 border border-amber-500/20 rounded-xl text-[11px] text-amber-300 space-y-1">
          <div class="font-bold flex items-center gap-1.5 text-amber-400">
            <span>🛡️</span> Como funciona a blindagem de caixa:
          </div>
          <p>
            Esta quantia é abatida automaticamente do dinheiro físico esperado na gaveta. Desta forma, no momento do <strong>Fecho Cego</strong>, o sistema sabe que o dinheiro saiu com motivo justo e não gerará falsa acusação de quebra. O Dono recebe um aviso no WhatsApp com o valor e motivo.
          </p>
        </div>

        <p v-if="erro" class="text-xs text-rose-400 font-semibold">
          {{ erro }}
        </p>

      </div>

      <!-- Ações -->
      <div class="mt-5 flex gap-3">
        <button 
          @click="submeterSangria"
          :disabled="loading"
          class="flex-1 py-3 bg-amber-500 hover:bg-amber-400 disabled:opacity-50 text-slate-950 font-black rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 active:scale-95"
        >
          <span>💸</span> {{ loading ? 'A Registar...' : 'Confirmar Saída de Dinheiro' }}
        </button>
        <button 
          @click="emit('close')"
          class="px-5 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs transition-all"
        >
          Cancelar
        </button>
      </div>

    </div>
  </div>
</template>
