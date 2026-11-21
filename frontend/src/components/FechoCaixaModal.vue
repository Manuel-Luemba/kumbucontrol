<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  isOpen: Boolean
})

const emit = defineEmits(['close', 'fechar-caixa-confirmado'])

const dinheiroContado = ref('')
const tpaContado = ref('')
const observacoes = ref('')
const loading = ref(false)

// Calculadora rápida de notas de Kwanzas
const notas = ref({
  n5000: 0,
  n2000: 0,
  n1000: 0,
  n500: 0,
  n200: 0
})

const mostrarCalculadora = ref(false)

const totalCalculadoNotas = computed(() => {
  return (
    (notas.value.n5000 * 5000) +
    (notas.value.n2000 * 2000) +
    (notas.value.n1000 * 1000) +
    (notas.value.n500 * 500) +
    (notas.value.n200 * 200)
  )
})

const aplicarCalculoNotas = () => {
  dinheiroContado.value = totalCalculadoNotas.value
  mostrarCalculadora.value = false
}

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const submeterFecho = () => {
  if (dinheiroContado.value === '' || tpaContado.value === '') {
    alert('Por favor, declare o valor do dinheiro físico e dos comprovativos de TPA.')
    return
  }

  loading.value = true
  emit('fechar-caixa-confirmado', {
    dinheiro_declarado: Number(dinheiroContado.value),
    tpa_declarado: Number(tpaContado.value),
    observacoes: observacoes.value
  })
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in">
    <div class="bg-slate-900 border border-slate-700 rounded-3xl max-w-lg w-full p-6 shadow-2xl relative">
      
      <!-- Cabeçalho -->
      <div class="flex items-center justify-between pb-4 border-b border-slate-800">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 flex items-center justify-center text-xl">
            🔒
          </div>
          <div>
            <h3 class="font-black text-white text-base">Fecho de Caixa Cego</h3>
            <p class="text-xs text-slate-400">Auditoria Automática & WhatsApp</p>
          </div>
        </div>
        <button @click="emit('close')" class="text-slate-400 hover:text-white text-lg">✕</button>
      </div>

      <!-- Explicação do Fecho Cego -->
      <div class="mt-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-xl text-xs text-amber-300">
        ⚠️ <strong>Atenção:</strong> Conte fisicamente as notas da gaveta e os papéis do TPA. O sistema <strong>não mostra o total de vendas</strong> para evitar fraudes. A comparação será enviada imediatamente ao telemóvel do Dono.
      </div>

      <!-- Formulário do Operador -->
      <div class="mt-5 space-y-4">
        
        <!-- Dinheiro Físico -->
        <div>
          <div class="flex items-center justify-between mb-1.5">
            <label class="text-xs font-bold text-slate-300">1. Dinheiro Vivo na Gaveta (Kz)</label>
            <button 
              type="button" 
              @click="mostrarCalculadora = !mostrarCalculadora"
              class="text-[11px] text-emerald-400 font-semibold hover:underline"
            >
              {{ mostrarCalculadora ? 'Fechar Contagem' : '🧮 Contar por Notas' }}
            </button>
          </div>

          <!-- Gaveta de Calculadora de Notas -->
          <div v-if="mostrarCalculadora" class="bg-slate-950 p-3 rounded-xl border border-slate-800 mb-3 space-y-2">
            <div class="grid grid-cols-2 gap-2 text-xs">
              <div>
                <span class="text-slate-400">5.000 Kz:</span>
                <input v-model.number="notas.n5000" type="number" min="0" class="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white font-bold" />
              </div>
              <div>
                <span class="text-slate-400">2.000 Kz:</span>
                <input v-model.number="notas.n2000" type="number" min="0" class="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white font-bold" />
              </div>
              <div>
                <span class="text-slate-400">1.000 Kz:</span>
                <input v-model.number="notas.n1000" type="number" min="0" class="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white font-bold" />
              </div>
              <div>
                <span class="text-slate-400">500 Kz:</span>
                <input v-model.number="notas.n500" type="number" min="0" class="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white font-bold" />
              </div>
            </div>
            <div class="pt-2 border-t border-slate-800 flex items-center justify-between">
              <span class="text-xs text-slate-300">Soma: <strong>{{ formatKz(totalCalculadoNotas) }}</strong></span>
              <button 
                type="button" 
                @click="aplicarCalculoNotas"
                class="px-2.5 py-1 bg-emerald-500 text-slate-950 text-xs font-bold rounded"
              >
                Usar este valor
              </button>
            </div>
          </div>

          <input 
            v-model="dinheiroContado" 
            type="number" 
            placeholder="Ex: 145000"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-white font-bold text-base focus:border-emerald-500 focus:outline-none"
          />
        </div>

        <!-- Comprovativos de TPA / MCX Express -->
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">2. Total nos Comprovativos de TPA / Express (Kz)</label>
          <input 
            v-model="tpaContado" 
            type="number" 
            placeholder="Ex: 80000"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-white font-bold text-base focus:border-emerald-500 focus:outline-none"
          />
        </div>

        <!-- Observações -->
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">Observações (Opcional)</label>
          <textarea 
            v-model="observacoes" 
            rows="2"
            placeholder="Ex: Nota de 2000 Kz rasgada ou troca de moedas..."
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
          ></textarea>
        </div>

      </div>

      <!-- Botões de Ação -->
      <div class="mt-6 flex items-center gap-3">
        <button 
          @click="emit('close')"
          class="flex-1 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-bold transition-all"
        >
          Cancelar
        </button>
        <button 
          @click="submeterFecho"
          :disabled="loading"
          class="flex-2 py-3 rounded-xl bg-rose-500 hover:bg-rose-400 text-white text-xs font-black transition-all shadow-lg shadow-rose-500/20 active:scale-98"
        >
          {{ loading ? 'A processar e Notificar...' : '🔒 ENVIAR FECHO AO DONO' }}
        </button>
      </div>

    </div>
  </div>
</template>
