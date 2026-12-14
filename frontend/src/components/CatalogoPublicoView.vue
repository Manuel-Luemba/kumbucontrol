<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { analisarVideoUrl } from '../utils/toast'

const props = defineProps({
  slug: {
    type: String,
    required: true
  }
})

const loading = ref(true)
const erro = ref('')
const loja = ref(null)
const categorias = ref([])
const produtos = ref([])

const busca = ref('')
const categoriaAtiva = ref('TODAS')
const carrinho = ref([]) // [{ produto, qtd }]
const carrinhoAberto = ref(false)
const nomeCliente = ref('')
const bairroEntrega = ref('')
const tipoPedido = ref('ENTREGA') // 'ENTREGA' | 'LOJA'
const produtoVideoAberto = ref(null)

const videoInfoAtual = computed(() => {
  if (!produtoVideoAberto.value?.video_url) return null
  return analisarVideoUrl(produtoVideoAberto.value.video_url)
})

const ehVideoNativo = (url) => {
  if (!url) return false
  return url.startsWith('data:video/') || /\.(mp4|webm|ogg|mov)(\?.*)?$/i.test(url.trim())
}

const formatKz = (val) => Number(val || 0).toLocaleString('pt-AO') + ' Kz'

const precoEfetivo = (prod) => {
  return (prod.preco_promocional && prod.preco_promocional > 0 && prod.preco_promocional < prod.preco_venda)
    ? prod.preco_promocional
    : prod.preco_venda
}

const percentualDesconto = (prod) => {
  if (!prod.preco_promocional || prod.preco_promocional >= prod.preco_venda) return 0
  return Math.round(((prod.preco_venda - prod.preco_promocional) / prod.preco_venda) * 100)
}

const carregarCatalogo = async () => {
  try {
    loading.value = true
    erro.value = ''
    const res = await axios.get(`/api/catalogo/${encodeURIComponent(props.slug)}`)
    loja.value = res.data.loja
    categorias.value = res.data.categorias || []
    produtos.value = res.data.produtos || []
    document.title = `${loja.value.nome} — Catálogo Online`
  } catch (err) {
    erro.value = err.response?.data?.erro || 'Não foi possível carregar o catálogo desta loja.'
  } finally {
    loading.value = false
  }
}

const produtosFiltrados = computed(() => {
  return produtos.value.filter(p => {
    const matchCat = categoriaAtiva.value === 'TODAS' || p.categoria_nome === categoriaAtiva.value
    const termo = busca.value.trim().toLowerCase()
    const matchBusca = !termo || p.nome.toLowerCase().includes(termo) || p.categoria_nome.toLowerCase().includes(termo)
    return matchCat && matchBusca
  })
})

const adicionarAoCarrinho = (prod) => {
  if (!prod.disponivel) return
  const existente = carrinho.value.find(i => i.produto.id === prod.id)
  if (existente) {
    if (existente.qtd < prod.stock_atual) existente.qtd++
  } else {
    carrinho.value.push({ produto: prod, qtd: 1 })
  }
}

const alterarQtd = (prodId, delta) => {
  const idx = carrinho.value.findIndex(i => i.produto.id === prodId)
  if (idx === -1) return
  const item = carrinho.value[idx]
  const nova = item.qtd + delta
  if (nova <= 0) {
    carrinho.value.splice(idx, 1)
  } else if (nova <= item.produto.stock_atual) {
    item.qtd = nova
  }
}

const totalItens = computed(() => carrinho.value.reduce((acc, i) => acc + i.qtd, 0))
const totalValor = computed(() => carrinho.value.reduce((acc, i) => acc + (precoEfetivo(i.produto) * i.qtd), 0))

const enviarPedidoWhatsApp = () => {
  if (!loja.value || carrinho.value.length === 0) return
  const telLimpo = (loja.value.telefone_whatsapp || '').replace(/\D/g, '')
  const telFinal = telLimpo.startsWith('244') ? telLimpo : `244${telLimpo}`

  const linhasItens = carrinho.value.map(
    i => `• ${i.qtd}x *${i.produto.nome}* — ${formatKz(precoEfetivo(i.produto) * i.qtd)}`
  ).join('\n')

  const entregaTxt = tipoPedido.value === 'ENTREGA'
    ? `🛵 *Entrega ao Domicílio*${bairroEntrega.value ? ` (${bairroEntrega.value})` : ''}`
    : `🏪 *Levantamento na Loja*`

  const msg = `Olá *${loja.value.nome}*! 👋\nVi o vosso catálogo online e gostaria de encomendar/reservar:\n\n${linhasItens}\n\n💰 *Total Estimado:* ${formatKz(totalValor.value)}\n${entregaTxt}${nomeCliente.value ? `\n👤 *Cliente:* ${nomeCliente.value}` : ''}\n\nPodem confirmar a disponibilidade e os dados para pagamento por Multicaixa Express?`

  window.open(`https://wa.me/${telFinal}?text=${encodeURIComponent(msg)}`, '_blank')
}

onMounted(carregarCatalogo)
</script>

<template>
  <div class="min-h-screen bg-slate-950 text-slate-100 pb-28">
    <!-- Loading -->
    <div v-if="loading" class="min-h-screen flex flex-col items-center justify-center gap-3">
      <div class="w-10 h-10 border-4 border-emerald-500 border-t-transparent rounded-full animate-spin"></div>
      <p class="text-xs text-slate-400 font-semibold">A abrir a montra da loja...</p>
    </div>

    <!-- Erro -->
    <div v-else-if="erro" class="min-h-screen flex items-center justify-center p-6">
      <div class="max-w-md w-full bg-slate-900 border border-slate-800 rounded-3xl p-8 text-center space-y-4">
        <div class="text-4xl">🏪</div>
        <h1 class="text-lg font-black text-white">Catálogo Indisponível</h1>
        <p class="text-xs text-slate-400">{{ erro }}</p>
        <a href="/" class="inline-block px-5 py-2.5 bg-emerald-500 text-slate-950 font-black rounded-xl text-xs">
          Ir para KumbuControl
        </a>
      </div>
    </div>

    <!-- Montra da Loja -->
    <template v-else-if="loja">
      <!-- Header / Capa -->
      <header class="bg-gradient-to-br from-slate-900 via-slate-900 to-emerald-950/50 border-b border-slate-800 sticky top-0 z-30 backdrop-blur-md">
        <div class="max-w-5xl mx-auto px-4 py-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div class="flex items-center gap-3">
              <div class="w-12 h-12 rounded-2xl bg-gradient-to-tr from-emerald-500 to-teal-400 text-slate-950 font-black text-xl flex items-center justify-center shadow-lg shadow-emerald-500/20 shrink-0">
                {{ loja.nome[0].toUpperCase() }}
              </div>
              <div>
                <div class="flex items-center gap-2 flex-wrap">
                  <h1 class="text-lg font-black text-white leading-tight">{{ loja.nome }}</h1>
                  <span class="text-[10px] font-black uppercase px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                    ✓ Stock em Tempo Real
                  </span>
                </div>
                <p class="text-[11px] text-slate-400 mt-0.5">
                  📍 {{ loja.endereco }}
                  <span v-if="loja.instagram_username" class="ml-2 text-pink-400 font-semibold">
                    • @{{ loja.instagram_username }}
                  </span>
                </p>
              </div>
            </div>

            <button
              v-if="totalItens > 0"
              @click="carrinhoAberto = true"
              class="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs rounded-xl shadow-lg shadow-emerald-500/20 flex items-center justify-center gap-2 active:scale-95 transition-all"
            >
              <span>🛍️</span> Ver Pedido ({{ totalItens }}) • {{ formatKz(totalValor) }}
            </button>
          </div>

          <!-- Busca e Categorias -->
          <div class="mt-4 flex flex-col sm:flex-row gap-2.5">
            <div class="relative flex-1">
              <span class="absolute left-3.5 top-2.5 text-slate-500 text-xs">🔍</span>
              <input
                v-model="busca"
                type="text"
                placeholder="Procurar artigo neste catálogo..."
                class="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div class="flex items-center gap-1.5 overflow-x-auto pb-1">
              <button
                @click="categoriaAtiva = 'TODAS'"
                class="px-3 py-1.5 rounded-xl text-[11px] font-bold shrink-0 transition-all"
                :class="categoriaAtiva === 'TODAS' ? 'bg-emerald-500 text-slate-950' : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'"
              >
                Todos ({{ produtos.length }})
              </button>
              <button
                v-for="cat in categorias"
                :key="cat"
                @click="categoriaAtiva = cat"
                class="px-3 py-1.5 rounded-xl text-[11px] font-bold shrink-0 transition-all"
                :class="categoriaAtiva === cat ? 'bg-emerald-500 text-slate-950' : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'"
              >
                {{ cat }}
              </button>
            </div>
          </div>
        </div>
      </header>

      <!-- Lista de Produtos -->
      <main class="max-w-5xl mx-auto px-4 py-6">
        <div v-if="produtosFiltrados.length === 0" class="py-16 text-center text-slate-500 text-xs">
          Nenhum artigo encontrado com essa pesquisa.
        </div>

        <div v-else class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3.5">
          <div
            v-for="prod in produtosFiltrados"
            :key="prod.id"
            class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden flex flex-col shadow-lg hover:border-emerald-500/40 transition-all"
            :class="!prod.disponivel ? 'opacity-60' : ''"
          >
            <!-- Imagem / Vídeo do Produto -->
            <div class="aspect-square bg-slate-950 relative flex items-center justify-center overflow-hidden group">
              <img
                v-if="prod.imagem_url"
                :src="prod.imagem_url"
                :alt="prod.nome"
                class="w-full h-full object-cover"
              />
              <video
                v-else-if="prod.video_url && ehVideoNativo(prod.video_url)"
                :src="prod.video_url"
                muted
                playsinline
                loop
                autoplay
                class="w-full h-full object-cover"
              ></video>
              <div v-else class="text-4xl text-slate-700">{{ prod.video_url ? '🎬' : '🛍️' }}</div>

              <span
                class="absolute top-2 left-2 text-[9px] font-black uppercase px-2 py-0.5 rounded-full backdrop-blur-md"
                :class="prod.disponivel ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-500/30' : 'bg-rose-950/90 text-rose-300 border border-rose-500/40'"
              >
                {{ prod.disponivel ? `${prod.stock_atual} un disponíveis` : 'Esgotado' }}
              </span>

              <span
                v-if="percentualDesconto(prod) > 0"
                class="absolute top-2 right-2 px-2 py-0.5 rounded-full bg-rose-600 text-white text-[9px] font-black shadow-lg"
              >
                -{{ percentualDesconto(prod) }}% OFF
              </span>

              <!-- Botão Play Vídeo Anúncio -->
              <button
                v-if="prod.video_url"
                type="button"
                @click.stop="produtoVideoAberto = prod"
                class="absolute bottom-2 right-2 px-2.5 py-1 rounded-full bg-gradient-to-r from-pink-600 to-purple-600 hover:scale-105 text-white text-[10px] font-black shadow-lg flex items-center gap-1 transition-all"
                title="Assistir vídeo de demonstração deste artigo"
              >
                <span>▶</span> Ver Vídeo
              </button>
            </div>

            <!-- Info -->
            <div class="p-3 flex-1 flex flex-col justify-between gap-2">
              <div>
                <span class="text-[10px] text-slate-500 font-semibold">{{ prod.categoria_nome }}</span>
                <h3 class="text-xs font-bold text-white leading-snug line-clamp-2 mt-0.5">{{ prod.nome }}</h3>
              </div>

              <div class="space-y-2 pt-1">
                <div class="flex items-baseline gap-1.5 flex-wrap">
                  <span class="text-sm font-black text-emerald-400">
                    {{ formatKz(precoEfetivo(prod)) }}
                  </span>
                  <span v-if="percentualDesconto(prod) > 0" class="text-[10px] text-slate-500 line-through">
                    {{ formatKz(prod.preco_venda) }}
                  </span>
                </div>
                <button
                  @click="adicionarAoCarrinho(prod)"
                  :disabled="!prod.disponivel"
                  class="w-full py-2 rounded-xl text-[11px] font-black transition-all active:scale-95"
                  :class="prod.disponivel ? 'bg-emerald-500 hover:bg-emerald-400 text-slate-950' : 'bg-slate-800 text-slate-500 cursor-not-allowed'"
                >
                  {{ prod.disponivel ? '+ Adicionar ao Pedido' : 'Indisponível' }}
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Rodapé com Pagamento -->
        <div class="mt-8 bg-slate-900/70 border border-slate-800 rounded-2xl p-4 text-xs text-slate-400 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2">
          <div>
            <strong class="text-slate-200">💳 Pagamento & Reservas:</strong> {{ loja.instrucoes_pagamento }}
          </div>
          <span class="text-[10px] text-slate-500 shrink-0">Powered by <strong class="text-emerald-400">KumbuControl Angola</strong></span>
        </div>
      </main>

      <!-- Barra Flutuante Mobile -->
      <div v-if="totalItens > 0 && !carrinhoAberto" class="fixed bottom-4 left-4 right-4 z-40 max-w-lg mx-auto">
        <button
          @click="carrinhoAberto = true"
          class="w-full py-3.5 px-5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-2xl shadow-2xl shadow-emerald-500/30 flex items-center justify-between text-xs active:scale-95 transition-all"
        >
          <span>🛍️ {{ totalItens }} {{ totalItens === 1 ? 'artigo' : 'artigos' }} no pedido</span>
          <span>Finalizar no WhatsApp • {{ formatKz(totalValor) }} →</span>
        </button>
      </div>

      <!-- Modal do Carrinho / Enviar WhatsApp -->
      <div v-if="carrinhoAberto" class="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4">
        <div class="bg-slate-900 border border-slate-800 w-full max-w-md rounded-t-3xl sm:rounded-3xl p-5 shadow-2xl max-h-[90vh] flex flex-col">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <h3 class="text-sm font-black text-white">🛍️ O Teu Pedido — {{ loja.nome }}</h3>
            <button @click="carrinhoAberto = false" class="text-slate-400 hover:text-white font-bold text-base">✕</button>
          </div>

          <div class="flex-1 overflow-y-auto py-3 space-y-2.5">
            <div
              v-for="item in carrinho"
              :key="item.produto.id"
              class="bg-slate-950 border border-slate-800 rounded-xl p-3 flex items-center justify-between gap-2"
            >
              <div class="min-w-0">
                <div class="text-xs font-bold text-white truncate">{{ item.produto.nome }}</div>
                <div class="text-[11px] text-emerald-400 font-bold">{{ formatKz(item.produto.preco_venda * item.qtd) }}</div>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <button @click="alterarQtd(item.produto.id, -1)" class="w-7 h-7 rounded-lg bg-slate-800 text-white font-black text-xs">-</button>
                <span class="text-xs font-black text-white w-5 text-center">{{ item.qtd }}</span>
                <button @click="alterarQtd(item.produto.id, 1)" class="w-7 h-7 rounded-lg bg-slate-800 text-white font-black text-xs">+</button>
              </div>
            </div>

            <div class="pt-2 space-y-2.5 text-xs">
              <div class="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  @click="tipoPedido = 'ENTREGA'"
                  class="py-2 rounded-xl font-bold border text-[11px]"
                  :class="tipoPedido === 'ENTREGA' ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300' : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  🛵 Entrega (Delivery)
                </button>
                <button
                  type="button"
                  @click="tipoPedido = 'LOJA'"
                  class="py-2 rounded-xl font-bold border text-[11px]"
                  :class="tipoPedido === 'LOJA' ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300' : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  🏪 Levantar na Loja
                </button>
              </div>

              <input
                v-model="nomeCliente"
                type="text"
                placeholder="O teu nome (opcional)"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
              />
              <input
                v-if="tipoPedido === 'ENTREGA'"
                v-model="bairroEntrega"
                type="text"
                placeholder="Bairro / Ponto de referência (ex: Kilamba, Talatona...)"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
              />
            </div>
          </div>

          <div class="pt-3 border-t border-slate-800 space-y-3">
            <div class="flex items-center justify-between text-sm font-black">
              <span class="text-slate-400">Total Estimado:</span>
              <span class="text-emerald-400">{{ formatKz(totalValor) }}</span>
            </div>
            <button
              @click="enviarPedidoWhatsApp"
              class="w-full py-3.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-2xl text-xs shadow-lg shadow-emerald-500/25 flex items-center justify-center gap-2 active:scale-95 transition-all"
            >
              <span>💬</span> Enviar Pedido / Reservar no WhatsApp
            </button>
          </div>
        </div>
      </div>

      <!-- Modal Player de Vídeo Estilo Reels / Anúncio -->
      <div v-if="produtoVideoAberto && videoInfoAtual" class="fixed inset-0 z-50 bg-slate-950/92 backdrop-blur-md flex items-center justify-center p-4">
        <div class="bg-slate-900 border border-pink-500/30 w-full max-w-md rounded-3xl overflow-hidden shadow-2xl flex flex-col max-h-[92vh]">
          <div class="flex items-center justify-between px-4 py-3 border-b border-slate-800">
            <div class="min-w-0 pr-2">
              <div class="text-xs font-black text-white truncate">🎬 {{ produtoVideoAberto.nome }}</div>
              <div class="text-[11px] text-emerald-400 font-black">{{ formatKz(produtoVideoAberto.preco_venda) }}</div>
            </div>
            <button
              @click="produtoVideoAberto = null"
              class="w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold text-xs shrink-0"
            >
              ✕
            </button>
          </div>

          <div class="bg-black flex items-center justify-center min-h-[340px] max-h-[62vh] overflow-hidden">
            <video
              v-if="videoInfoAtual.tipo === 'native'"
              :src="videoInfoAtual.src"
              controls
              autoplay
              playsinline
              loop
              class="w-full h-full max-h-[62vh] object-contain"
            ></video>

            <iframe
              v-else-if="videoInfoAtual.tipo === 'iframe'"
              :src="videoInfoAtual.src"
              class="w-full h-[460px] border-0"
              allow="autoplay; encrypted-media; picture-in-picture"
              allowfullscreen
            ></iframe>

            <div v-else class="p-8 text-center space-y-3">
              <div class="text-4xl">🎬</div>
              <p class="text-xs text-slate-300">Este vídeo está hospedado numa plataforma externa.</p>
              <a
                :href="videoInfoAtual.original"
                target="_blank"
                class="inline-block px-5 py-2.5 bg-pink-600 hover:bg-pink-500 text-white font-black rounded-xl text-xs"
              >
                Abrir Vídeo Externo ↗
              </a>
            </div>
          </div>

          <div class="p-4 border-t border-slate-800 flex items-center gap-2">
            <button
              v-if="produtoVideoAberto.disponivel"
              @click="adicionarAoCarrinho(produtoVideoAberto); produtoVideoAberto = null; carrinhoAberto = true"
              class="flex-1 py-3 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-xs shadow-lg active:scale-95 transition-all"
            >
              🛍️ Quero Este! ({{ formatKz(produtoVideoAberto.preco_venda) }})
            </button>
            <span v-else class="flex-1 text-center py-2.5 bg-slate-800 text-rose-400 rounded-xl text-xs font-bold">
              Artigo Esgotado no Momento
            </span>
            <a
              v-if="videoInfoAtual.original"
              :href="videoInfoAtual.original"
              target="_blank"
              class="px-3.5 py-3 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold rounded-xl text-xs shrink-0"
              title="Abrir vídeo original"
            >
              ↗
            </a>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
