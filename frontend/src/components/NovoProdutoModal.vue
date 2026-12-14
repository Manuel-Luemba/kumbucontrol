<script setup>
import { ref, watch } from 'vue'
import { comprimirImagemParaBase64, lerVideoParaBase64 } from '../utils/toast'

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
const prodPrecoPromocional = ref(null)
const prodPrecoCusto = ref(null)
const prodStockAtual = ref(10)
const prodStockMinimo = ref(5)
const prodCodigoBarras = ref('')
const prodImagemUrl = ref('')
const prodVideoUrl = ref('')
const prodDestaqueVitrine = ref(false)

const onSelecionarFoto = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  try {
    prodImagemUrl.value = await comprimirImagemParaBase64(file)
  } catch (err) {
    erro.value = err.message
  }
}

const onSelecionarVideo = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  try {
    erro.value = ''
    prodVideoUrl.value = await lerVideoParaBase64(file, 4)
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
    prodPrecoPromocional.value = null
    prodPrecoCusto.value = null
    prodStockAtual.value = 10
    prodStockMinimo.value = 5
    prodCodigoBarras.value = ''
    prodImagemUrl.value = ''
    prodVideoUrl.value = ''
    prodDestaqueVitrine.value = false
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
    preco_promocional: prodPrecoPromocional.value ? Number(prodPrecoPromocional.value) : null,
    preco_custo: prodPrecoCusto.value ? Number(prodPrecoCusto.value) : 0,
    stock_atual: Number(prodStockAtual.value || 0),
    stock_minimo: Number(prodStockMinimo.value || 5),
    codigo_barras: prodCodigoBarras.value.trim() || null,
    imagem_url: prodImagemUrl.value || null,
    video_url: prodVideoUrl.value.trim() || null,
    destaque_vitrine: Boolean(prodDestaqueVitrine.value)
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

        <div>
          <label class="block text-xs font-bold text-rose-300 mb-1">
            🏷️ Preço Promocional (Kz) <span class="text-slate-500 text-[10px]">(Opcional — mostra selo % OFF no Catálogo)</span>
          </label>
          <input
            type="number"
            v-model="prodPrecoPromocional"
            placeholder="Deixe vazio se não estiver em promoção"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-rose-300 font-bold placeholder-slate-600 focus:outline-none focus:border-rose-500"
          />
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

        <!-- Vídeo de Anúncio (Opcional - Reels, TikTok, YouTube Shorts ou Upload Curto) -->
        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-3 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <label class="text-xs font-bold text-pink-300 flex items-center gap-1.5">
              <span>🎬</span> Vídeo de Anúncio (Catálogo Online)
            </label>
            <div class="flex items-center gap-2">
              <label class="px-2.5 py-1 bg-pink-500/15 hover:bg-pink-500 text-pink-300 hover:text-white border border-pink-500/30 rounded-lg text-[10px] font-bold cursor-pointer transition-all">
                Carregar Vídeo (até 4MB)
                <input type="file" accept="video/mp4,video/webm,video/quicktime" @change="onSelecionarVideo" class="hidden" />
              </label>
              <button v-if="prodVideoUrl" type="button" @click="prodVideoUrl = ''" class="text-[10px] text-rose-400 hover:underline font-bold">
                Remover
              </button>
            </div>
          </div>
          <input
            v-if="!prodVideoUrl.startsWith('data:video/')"
            type="text"
            v-model="prodVideoUrl"
            placeholder="Ou cole o link do Instagram Reels, TikTok, YouTube Shorts ou MP4..."
            class="w-full bg-slate-900 border border-slate-800 rounded-xl px-3 py-2 text-[11px] text-white placeholder-slate-500 focus:outline-none focus:border-pink-500"
          />
          <div v-else class="flex items-center gap-2 text-[11px] text-emerald-400 font-bold bg-emerald-500/10 border border-emerald-500/20 rounded-xl px-3 py-2">
            <span>✓</span> Vídeo curto carregado e pronto para o anúncio!
          </div>
        </div>

        <!-- Opção Opt-in: Anunciar na Vitrine Principal do KumbuControl (Por defeito: NÃO) -->
        <label class="flex items-center justify-between gap-3 bg-slate-950 border border-slate-800 hover:border-amber-500/40 rounded-2xl p-3 cursor-pointer transition-all">
          <div>
            <div class="text-xs font-bold text-amber-300 flex items-center gap-1.5">
              <span>🌟</span> Anunciar na Vitrine Principal do KumbuControl
            </div>
            <p class="text-[10px] text-slate-400 mt-0.5">
              Desligado por defeito. Ative apenas nos artigos que deseja destacar publicamente na página inicial.
            </p>
          </div>
          <input
            type="checkbox"
            v-model="prodDestaqueVitrine"
            class="w-4 h-4 accent-amber-400 rounded shrink-0"
          />
        </label>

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

        <!-- Vídeo de Anúncio (Opcional - Reels, TikTok, YouTube Shorts ou Upload Curto) -->
        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-3 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <label class="text-xs font-bold text-pink-300 flex items-center gap-1.5">
              <span>🎬</span> Vídeo de Anúncio (Catálogo Online)
            </label>
            <div class="flex items-center gap-2">
              <label class="px-2.5 py-1 bg-pink-500/15 hover:bg-pink-500 text-pink-300 hover:text-white border border-pink-500/30 rounded-lg text-[10px] font-bold cursor-pointer transition-all">
                Carregar Vídeo (até 4MB)
                <input type="file" accept="video/mp4,video/webm,video/quicktime" @change="onSelecionarVideo" class="hidden" />
              </label>
              <button v-if="prodVideoUrl" type="button" @click="prodVideoUrl = ''" class="text-[10px] text-rose-400 hover:underline font-bold">
                Remover
              </button>
            </div>
          </div>
          <input
            v-if="!prodVideoUrl.startsWith('data:video/')"
            type="text"
            v-model="prodVideoUrl"
            placeholder="Ou cole o link do Instagram Reels, TikTok, YouTube Shorts ou MP4..."
            class="w-full bg-slate-900 border border-slate-800 rounded-xl px-3 py-2 text-[11px] text-white placeholder-slate-500 focus:outline-none focus:border-pink-500"
          />
          <div v-else class="flex items-center gap-2 text-[11px] text-emerald-400 font-bold bg-emerald-500/10 border border-emerald-500/20 rounded-xl px-3 py-2">
            <span>✓</span> Vídeo curto carregado e pronto para o anúncio!
          </div>
        </div>

        <!-- Opção Opt-in: Anunciar na Vitrine Principal do KumbuControl (Por defeito: NÃO) -->
        <label class="flex items-center justify-between gap-3 bg-slate-950 border border-slate-800 hover:border-amber-500/40 rounded-2xl p-3 cursor-pointer transition-all">
          <div>
            <div class="text-xs font-bold text-amber-300 flex items-center gap-1.5">
              <span>🌟</span> Anunciar na Vitrine Principal do KumbuControl
            </div>
            <p class="text-[10px] text-slate-400 mt-0.5">
              Desligado por defeito. Ative apenas nos artigos que deseja destacar publicamente na página inicial.
            </p>
          </div>
          <input
            type="checkbox"
            v-model="prodDestaqueVitrine"
            class="w-4 h-4 accent-amber-400 rounded shrink-0"
          />
        </label>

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
