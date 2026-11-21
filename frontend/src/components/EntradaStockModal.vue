<script setup>
import { ref } from 'vue'

const props = defineProps({
  isOpen: Boolean,
  produtos: Array
})

const emit = defineEmits(['close', 'confirmar-abastecimento'])

const produtoId = ref('')
const quantidade = ref(10)
const motivo = ref('Abastecimento de Fornecedor / Armazém')
const loading = ref(false)

const salvar = () => {
  if (!produtoId.value || quantidade.value <= 0) {
    alert('Selecione um produto e uma quantidade válida.')
    return
  }

  loading.value = true
  emit('confirmar-abastecimento', {
    produto_id: Number(produtoId.value),
    quantidade: Number(quantidade.value),
    motivo: motivo.value
  })
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in">
    <div class="bg-slate-900 border border-slate-700 rounded-3xl max-w-md w-full p-6 shadow-2xl">
      
      <div class="flex items-center justify-between pb-4 border-b border-slate-800">
        <h3 class="font-black text-white text-base">📦 Abastecer Stock de Mercadoria</h3>
        <button @click="emit('close')" class="text-slate-400 hover:text-white text-lg">✕</button>
      </div>

      <div class="mt-4 space-y-4">
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">Produto a Abastecer</label>
          <select 
            v-model="produtoId"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
          >
            <option value="" disabled>Selecione o produto...</option>
            <option v-for="p in produtos" :key="p.id" :value="p.id">
              {{ p.nome }} (Stock Atual: {{ p.stock_atual }})
            </option>
          </select>
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">Quantidade que Entrou</label>
          <input 
            v-model.number="quantidade"
            type="number" 
            min="1"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-white font-bold text-base focus:border-emerald-500 focus:outline-none"
          />
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">Origem / Motivo</label>
          <input 
            v-model="motivo"
            type="text" 
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
          />
        </div>
      </div>

      <div class="mt-6 flex items-center gap-3">
        <button 
          @click="emit('close')"
          class="flex-1 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold"
        >
          Cancelar
        </button>
        <button 
          @click="salvar"
          :disabled="loading"
          class="flex-1 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black transition-all"
        >
          Confirmar Entrada
        </button>
      </div>

    </div>
  </div>
</template>
