<script setup>
import { ref, watch } from 'vue'
import { comprimirImagemParaBase64, lerVideoParaBase64 } from '../utils/toast'

const props = defineProps({
  isOpen: Boolean,
  produto: Object,
  categorias: Array,
  loading: Boolean
})

const emit = defineEmits(['close', 'salvar-edicao'])

const nome = ref('')
const precoVenda = ref(0)
const precoPromocional = ref(null)
const precoCusto = ref(0)
const stockMinimo = ref(5)
const codigoBarras = ref('')
const imagemUrl = ref('')
const videoUrl = ref('')
const destaqueVitrine = ref(false)
const erro = ref('')

const onSelecionarFoto = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  try {
    imagemUrl.value = await comprimirImagemParaBase64(file)
  } catch (err) {
    erro.value = err.message
  }
}

const onSelecionarVideo = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  try {
    erro.value = ''
    videoUrl.value = await lerVideoParaBase64(file, 4)
  } catch (err) {
    erro.value = err.message
  }
}

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

watch(() => props.produto, (novo) => {
  if (novo) {
    nome.value = novo.nome || ''
    precoVenda.value = novo.preco_venda || 0
    precoPromocional.value = novo.preco_promocional || null
    precoCusto.value = novo.preco_custo || 0
    stockMinimo.value = novo.stock_minimo || 5
    codigoBarras.value = novo.codigo_barras || ''
    imagemUrl.value = novo.imagem_url || ''
    videoUrl.value = novo.video_url || ''
    destaqueVitrine.value = Boolean(novo.destaque_vitrine)
    erro.value = ''
  }
}, { immediate: true })

const submeter = () => {
  if (!nome.value.trim()) {
    erro.value = 'O nome do artigo é obrigatório.'
    return
  }
  if (!precoVenda.value || Number(precoVenda.value) <= 0) {
    erro.value = 'O preço de venda deve ser superior a 0 Kz.'
    return
  }

  erro.value = ''
  emit('salvar-edicao', props.produto.id, {
    nome: nome.value.trim(),
    preco_venda: Number(precoVenda.value),
    preco_promocional: precoPromocional.value ? Number(precoPromocional.value) : 0,
    preco_custo: Number(precoCusto.value || 0),
    stock_minimo: Number(stockMinimo.value || 5),
    codigo_barras: codigoBarras.value.trim() || null,
    imagem_url: imagemUrl.value || '',
    video_url: videoUrl.value.trim() || '',
    destaque_vitrine: Boolean(destaqueVitrine.value)
  })
}
</script>

<template>
  <div v-if="isOpen && produto" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm overflow-y-auto">
    <div class="relative w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col my-8">
      
      <!-- Cabeçalho -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20 flex items-center justify-center text-lg font-black">
            ✏️
          </div>
          <div>
            <h3 class="text-sm font-black text-white">Editar Artigo (Dono)</h3>
            <p class="text-[11px] text-slate-400">Atualizar preço e informações no balcão</p>
          </div>
        </div>
        <button 
          @click="emit('close')"
          class="w-7 h-7 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-xs font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <!-- Erro -->
      <div v-if="erro" class="mt-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-semibold">
        {{ erro }}
      </div>

      <!-- Stock Atual (Informativo) -->
      <div class="mt-4 bg-slate-950 border border-slate-800 p-3 rounded-2xl flex items-center justify-between">
        <div>
          <span class="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Stock em Armazém</span>
          <p class="text-xs text-slate-200 font-semibold">{{ produto.nome }}</p>
        </div>
        <span class="px-2.5 py-1 rounded-lg text-xs font-black bg-slate-800 text-emerald-400 border border-slate-700">
          {{ produto.stock_atual }} un
        </span>
      </div>

      <form @submit.prevent="submeter" class="mt-4 space-y-3.5">
        
        <!-- Nome -->
        <div>
          <label class="block text-xs font-bold text-slate-400 mb-1">Nome do Artigo</label>
          <input 
            type="text" 
            v-model="nome"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500 font-semibold"
          />
        </div>

        <!-- Preços: Venda e Custo -->
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1">Preço Venda (Kz)</label>
            <input 
              type="number" 
              v-model="precoVenda"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs font-bold text-emerald-400 focus:outline-none focus:border-emerald-500"
            />
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1">Preço Custo (Kz)</label>
            <input 
              type="number" 
              v-model="precoCusto"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs font-bold text-slate-300 focus:outline-none focus:border-slate-600"
            />
          </div>
        </div>

        <!-- Preço Promocional (Opcional) -->
        <div>
          <label class="block text-xs font-bold text-rose-300 mb-1">🏷️ Preço Promocional (Kz - Opcional)</label>
          <input
            type="number"
            v-model="precoPromocional"
            placeholder="Deixe vazio para preço normal"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs font-bold text-rose-300 placeholder-slate-600 focus:outline-none focus:border-rose-500"
          />
        </div>

        <!-- Margem Calculada -->
        <div class="text-[11px] text-slate-400 flex items-center justify-between px-1">
          <span>Lucro Unitário Estimado:</span>
          <strong :class="(precoVenda - precoCusto) >= 0 ? 'text-emerald-400' : 'text-rose-400'">
            {{ formatKz(precoVenda - precoCusto) }}
          </strong>
        </div>

        <!-- Stock Mínimo e Código de Barras -->
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1">Alerta Stock Mínimo</label>
            <input 
              type="number" 
              v-model="stockMinimo"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500"
            />
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1">Código de Barras</label>
            <input 
              type="text" 
              v-model="codigoBarras"
              placeholder="Ex: 560123456789"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500"
            />
          </div>
        </div>

        <!-- Foto do Produto -->
        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-3 flex items-center gap-3">
          <div class="w-14 h-14 rounded-xl bg-slate-900 border border-slate-800 overflow-hidden flex items-center justify-center shrink-0">
            <img v-if="imagemUrl" :src="imagemUrl" alt="Foto" class="w-full h-full object-cover" />
            <span v-else class="text-xl text-slate-600">📷</span>
          </div>
          <div class="flex-1 min-w-0">
            <label class="block text-xs font-bold text-slate-400 mb-1">Foto do Artigo</label>
            <div class="flex items-center gap-2">
              <label class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-[11px] font-bold cursor-pointer transition-all">
                Alterar Foto
                <input type="file" accept="image/*" @change="onSelecionarFoto" class="hidden" />
              </label>
              <button v-if="imagemUrl" type="button" @click="imagemUrl = ''" class="text-[11px] text-rose-400 hover:underline font-semibold">
                Remover
              </button>
            </div>
          </div>
        </div>

        <!-- Vídeo de Anúncio -->
        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-3 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <label class="text-xs font-bold text-pink-300 flex items-center gap-1.5">
              <span>🎬</span> Vídeo de Anúncio
            </label>
            <div class="flex items-center gap-2">
              <label class="px-2.5 py-1 bg-pink-500/15 hover:bg-pink-500 text-pink-300 hover:text-white border border-pink-500/30 rounded-lg text-[10px] font-bold cursor-pointer transition-all">
                Carregar (até 4MB)
                <input type="file" accept="video/mp4,video/webm,video/quicktime" @change="onSelecionarVideo" class="hidden" />
              </label>
              <button v-if="videoUrl" type="button" @click="videoUrl = ''" class="text-[10px] text-rose-400 hover:underline font-bold">
                Remover
              </button>
            </div>
          </div>
          <input
            v-if="!videoUrl.startsWith('data:video/')"
            type="text"
            v-model="videoUrl"
            placeholder="Link Instagram Reels, TikTok, YouTube Shorts ou MP4..."
            class="w-full bg-slate-900 border border-slate-800 rounded-xl px-3 py-2 text-[11px] text-white placeholder-slate-500 focus:outline-none focus:border-pink-500"
          />
          <div v-else class="flex items-center gap-2 text-[11px] text-emerald-400 font-bold bg-emerald-500/10 border border-emerald-500/20 rounded-xl px-3 py-2">
            <span>✓</span> Vídeo curto anexado a este produto!
          </div>
        </div>

        <!-- Opção Opt-in: Anunciar na Vitrine Principal do KumbuControl -->
        <label class="flex items-center justify-between gap-3 bg-slate-950 border border-slate-800 hover:border-amber-500/40 rounded-2xl p-3 cursor-pointer transition-all">
          <div>
            <div class="text-xs font-bold text-amber-300 flex items-center gap-1.5">
              <span>🌟</span> Anunciar na Vitrine Principal
            </div>
            <p class="text-[10px] text-slate-400 mt-0.5">
              Quando ativo, este produto aparece em destaque na página inicial do KumbuControl.
            </p>
          </div>
          <input
            type="checkbox"
            v-model="destaqueVitrine"
            class="w-4 h-4 accent-amber-400 rounded shrink-0"
          />
        </label>

        <!-- Botões -->
        <div class="pt-3 border-t border-slate-800 flex items-center justify-end gap-2.5">
          <button 
            type="button" 
            @click="emit('close')"
            class="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-400 hover:text-white hover:bg-slate-800 transition-all"
          >
            Cancelar
          </button>
          <button 
            type="submit" 
            :disabled="loading"
            class="px-5 py-2.5 rounded-xl text-xs font-black bg-amber-500 hover:bg-amber-400 text-slate-950 transition-all shadow-lg shadow-amber-500/20 active:scale-95 flex items-center gap-1.5"
          >
            <span>💾</span> {{ loading ? 'A guardar...' : 'Salvar Alterações' }}
          </button>
        </div>

      </form>
    </div>
  </div>
</template>
