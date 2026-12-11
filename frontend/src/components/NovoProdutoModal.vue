<script setup>
import { ref, watch } from 'vue'
import { comprimirImagemParaBase64 } from '../utils/toast'

const props = defineProps({
  isOpen: Boolean,
  categorias: Array,
  loading: Boolean
})

const emit = defineEmits(['close', 'salvar-produto', 'salvar-categoria'])

const activeTab = ref('produto') // 'produto' ou 'categoria'

// Form Produto
const prodNome = ref('')
const prodCategoriaId = ref('')
const prodPrecoVenda = ref(null)
const prodPrecoCusto = ref(null)
const prodStockAtual = ref(10)
const prodStockMinimo = ref(5)
const prodCodigoBarras = ref('')
const prodImagemUrl = ref('')

const onSelecionarFoto = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  try {
    prodImagemUrl.value = await comprimirImagemParaBase64(file)
  } catch (err) {
    erro.value = err.message
  }
}

// Form Categoria
const catNome = ref('')

const erro = ref('')

watch(() => props.isOpen, (newVal) => {
  if (newVal) {
    erro.value = ''
    catNome.value = ''
    prodNome.value = ''
    prodCategoriaId.value = props.categorias && props.categorias.length > 0 ? props.categorias[0].id : ''
    prodPrecoVenda.value = null
    prodPrecoCusto.value = null
    prodStockAtual.value = 10
    prodStockMinimo.value = 5
    prodCodigoBarras.value = ''
    prodImagemUrl.value = ''
  }
})

const submeterProduto = () => {
  if (!prodNome.value.trim()) {
    erro.value = 'O nome do produto é obrigatório.'
    return
  }
  if (!prodPrecoVenda.value || Number(prodPrecoVenda.value) <= 0) {
    erro.value = 'O preço de venda deve ser maior que 0 Kz.'
    return
  }

  erro.value = ''
  emit('salvar-produto', {
    nome: prodNome.value.trim(),
    categoria_id: prodCategoriaId.value ? Number(prodCategoriaId.value) : null,
    preco_venda: Number(prodPrecoVenda.value),
    preco_custo: prodPrecoCusto.value ? Number(prodPrecoCusto.value) : 0,
    stock_atual: Number(prodStockAtual.value || 0),
    stock_minimo: Number(prodStockMinimo.value || 5),
    codigo_barras: prodCodigoBarras.value.trim() || null,
    imagem_url: prodImagemUrl.value || null
  })
}

const submeterCategoria = () => {
  if (!catNome.value.trim()) {
    erro.value = 'O nome da categoria é obrigatório.'
    return
  }

  erro.value = ''
  emit('salvar-categoria', {
    nome: catNome.value.trim()
  })
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm overflow-y-auto">
    <div class="relative w-full max-w-lg bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col my-8">
      
      <!-- Cabeçalho -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center justify-center text-lg font-black">
            📦
          </div>
          <div>
            <h3 class="text-sm font-black text-white">Gestão do Catálogo</h3>
            <p class="text-[11px] text-slate-400">Cadastrar produtos e organizar categorias</p>
          </div>
        </div>
        <button 
          @click="emit('close')"
          class="w-7 h-7 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-xs font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <!-- Abas Internas -->
      <div class="mt-4 flex bg-slate-950 p-1 rounded-xl border border-slate-800">
        <button
          @click="activeTab = 'produto'"
          class="flex-1 py-2 text-xs font-bold rounded-lg transition-all"
          :class="activeTab === 'produto' ? 'bg-emerald-500 text-slate-950 shadow-sm' : 'text-slate-400 hover:text-white'"
        >
          ➕ Novo Produto
        </button>
        <button
          @click="activeTab = 'categoria'"
          class="flex-1 py-2 text-xs font-bold rounded-lg transition-all"
          :class="activeTab === 'categoria' ? 'bg-emerald-500 text-slate-950 shadow-sm' : 'text-slate-400 hover:text-white'"
        >
          🏷️ Nova Categoria
        </button>
      </div>

      <!-- FORMULÁRIO 1: NOVO PRODUTO -->
      <div v-if="activeTab === 'produto'" class="mt-4 space-y-3.5">
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">
            Nome do Produto / Artigo <span class="text-rose-400">*</span>
          </label>
          <input 
            type="text"
            v-model="prodNome"
            placeholder="Ex: Arroz Tio Lucas 1kg / Fanta Laranja Lata"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500"
          />
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <div class="flex justify-between items-center mb-1">
              <label class="text-xs font-bold text-slate-300">Categoria</label>
              <button 
                type="button" 
                @click="activeTab = 'categoria'" 
                class="text-[10px] text-emerald-400 hover:underline font-bold"
              >
                + Criar Nova
              </button>
            </div>
            <select
              v-model="prodCategoriaId"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            >
              <option value="">Geral / Sem Categoria</option>
              <option v-for="cat in categorias" :key="cat.id" :value="cat.id">
                {{ cat.nome }}
              </option>
            </select>
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">Código de Barras / SKU (Opcional)</label>
            <input 
              type="text"
              v-model="prodCodigoBarras"
              placeholder="Ex: 560123456789"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500"
            />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">
              Preço de Venda (Kz) <span class="text-rose-400">*</span>
            </label>
            <input 
              type="number"
              v-model="prodPrecoVenda"
              placeholder="Ex: 850"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-sm font-black text-emerald-400 placeholder-slate-600 focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">
              Preço de Custo (Kz) <span class="text-slate-500 text-[10px]">(para cálculo de lucro)</span>
            </label>
            <input 
              type="number"
              v-model="prodPrecoCusto"
              placeholder="Ex: 600"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-slate-300 placeholder-slate-600 focus:outline-none focus:border-emerald-500"
            />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">Stock Inicial (Unidades)</label>
            <input 
              type="number"
              v-model="prodStockAtual"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">Stock Mínimo para Alerta</label>
            <input 
              type="number"
              v-model="prodStockMinimo"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>
        </div>

        <!-- Foto do Produto (Opcional - para Balcão e Catálogo Online) -->
        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-3 flex items-center gap-3">
          <div class="w-14 h-14 rounded-xl bg-slate-900 border border-slate-800 overflow-hidden flex items-center justify-center shrink-0">
            <img v-if="prodImagemUrl" :src="prodImagemUrl" alt="Preview" class="w-full h-full object-cover" />
            <span v-else class="text-xl text-slate-600">📷</span>
          </div>
          <div class="flex-1 min-w-0">
            <label class="block text-xs font-bold text-slate-300 mb-1">Foto do Produto (Catálogo Online & POS)</label>
            <div class="flex items-center gap-2">
              <label class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-[11px] font-bold cursor-pointer transition-all">
                Escolher Foto
                <input type="file" accept="image/*" @change="onSelecionarFoto" class="hidden" />
              </label>
              <button v-if="prodImagemUrl" type="button" @click="prodImagemUrl = ''" class="text-[11px] text-rose-400 hover:underline font-semibold">
                Remover
              </button>
            </div>
          </div>
        </div>

        <p v-if="erro" class="text-xs text-rose-400 font-semibold">
          {{ erro }}
        </p>

        <!-- Botão Salvar Produto -->
        <div class="pt-3 flex gap-3">
          <button 
            @click="submeterProduto"
            :disabled="loading"
            class="flex-1 py-3 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-black rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/20 active:scale-95"
          >
            <span>💾</span> {{ loading ? 'A Registar...' : 'Gravar Produto no Catálogo' }}
          </button>
          <button 
            @click="emit('close')"
            class="px-5 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs transition-all"
          >
            Cancelar
          </button>
        </div>
      </div>

      <!-- FORMULÁRIO 2: NOVA CATEGORIA -->
      <div v-else class="mt-4 space-y-4">
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">
            Nome da Nova Categoria <span class="text-rose-400">*</span>
          </label>
          <input 
            type="text"
            v-model="catNome"
            placeholder="Ex: Frescos, Bebidas, Higiene, Congelados, Cereais..."
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500"
          />
        </div>

        <!-- Categorias já existentes -->
        <div>
          <span class="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
            Categorias já Registadas:
          </span>
          <div class="flex flex-wrap gap-1.5 max-h-36 overflow-y-auto">
            <span 
              v-for="c in categorias" 
              :key="c.id"
              class="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 text-xs font-medium"
            >
              {{ c.nome }}
              <span class="text-[10px] text-slate-500 ml-1">({{ c.total_produtos }} prods)</span>
            </span>
          </div>
        </div>

        <!-- Foto do Produto (Opcional - para Balcão e Catálogo Online) -->
        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-3 flex items-center gap-3">
          <div class="w-14 h-14 rounded-xl bg-slate-900 border border-slate-800 overflow-hidden flex items-center justify-center shrink-0">
            <img v-if="prodImagemUrl" :src="prodImagemUrl" alt="Preview" class="w-full h-full object-cover" />
            <span v-else class="text-xl text-slate-600">📷</span>
          </div>
          <div class="flex-1 min-w-0">
            <label class="block text-xs font-bold text-slate-300 mb-1">Foto do Produto (Catálogo Online & POS)</label>
            <div class="flex items-center gap-2">
              <label class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-[11px] font-bold cursor-pointer transition-all">
                Escolher Foto
                <input type="file" accept="image/*" @change="onSelecionarFoto" class="hidden" />
              </label>
              <button v-if="prodImagemUrl" type="button" @click="prodImagemUrl = ''" class="text-[11px] text-rose-400 hover:underline font-semibold">
                Remover
              </button>
            </div>
          </div>
        </div>

        <p v-if="erro" class="text-xs text-rose-400 font-semibold">
          {{ erro }}
        </p>

        <!-- Botão Salvar Categoria -->
        <div class="pt-3 flex gap-3">
          <button 
            @click="submeterCategoria"
            :disabled="loading"
            class="flex-1 py-3 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-black rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/20 active:scale-95"
          >
            <span>🏷️</span> {{ loading ? 'A Criar...' : 'Gravar Nova Categoria' }}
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
  </div>
</template>
