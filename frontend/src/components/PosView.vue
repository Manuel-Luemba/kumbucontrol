<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { tocarBeepScanner } from '../utils/audio'
import { toast } from '../utils/toast'
import BarcodeScannerModal from './BarcodeScannerModal.vue'

const props = defineProps({
  produtos: {
    type: Array,
    default: () => []
  },
  caixaStatus: {
    type: Object,
    default: null
  },
  carrinho: {
    type: Array,
    default: () => []
  },
  isDono: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'add-to-cart',
  'remove-from-cart',
  'update-cart-qty',
  'clear-cart',
  'finalizar-venda',
  'abrir-modal-stock',
  'abrir-modal-novo-produto',
  'abrir-modal-editar-produto',
  'abrir-modal-sangria',
  'abrir-historico',
  'abrir-caixa'
])

const busca = ref('')
const categoriaAtiva = ref('TODAS')
const formaPagamento = ref('DINHEIRO')
const valorFundoAbertura = ref(20000)

// Calculadora de Troco e Pagamento Misto
const valorEntregue = ref(null)
const mistoDinheiro = ref(null)
const mistoTpa = ref(null)
const mistoNotaEntregue = ref(null)

// Social Commerce, Delivery & Scanner de Câmara
const isScannerOpen = ref(false)
const canalVenda = ref('BALCAO') // 'BALCAO', 'INSTAGRAM', 'WHATSAPP'
const tipoEntrega = ref('BALCAO') // 'BALCAO', 'DELIVERY'
const taxaEntrega = ref(0)
const enderecoEntrega = ref('')
const descontoVenda = ref(0)

const precoUnitarioEfetivo = (prod) => {
  return (prod.preco_promocional && prod.preco_promocional > 0 && prod.preco_promocional < prod.preco_venda)
    ? prod.preco_promocional
    : prod.preco_venda
}

const onCodigoLidoCamara = (codigo) => {
  const termo = String(codigo || '').trim().toLowerCase()
  const match = props.produtos.find(p => p.codigo_barras && p.codigo_barras.toLowerCase() === termo)
  if (match) {
    if (match.stock_atual > 0) {
      tocarBeepScanner()
      emit('add-to-cart', match)
      toast.success(`Adicionado: ${match.nome}`)
    } else {
      toast.warning(`Produto '${match.nome}' encontrado, mas está esgotado!`)
    }
  } else {
    busca.value = codigo
    toast.info(`Código lido: ${codigo} (nenhum produto exato encontrado)`)
  }
}

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const subtotalCarrinho = computed(() => {
  return props.carrinho.reduce((sum, item) => sum + (precoUnitarioEfetivo(item.produto) * item.quantidade), 0)
})

const totalVenda = computed(() => {
  const taxa = tipoEntrega.value === 'DELIVERY' ? Number(taxaEntrega.value || 0) : 0
  const desc = Math.min(subtotalCarrinho.value, Math.max(0, Number(descontoVenda.value || 0)))
  return Math.max(0, subtotalCarrinho.value - desc) + Math.max(0, taxa)
})

const trocoCalculado = computed(() => {
  if (formaPagamento.value === 'DINHEIRO' && valorEntregue.value) {
    const diff = Number(valorEntregue.value) - totalVenda.value
    return diff > 0 ? diff : 0
  }
  return 0
})

const trocoMistoCalculado = computed(() => {
  if (formaPagamento.value === 'MISTO' && mistoNotaEntregue.value) {
    const diff = Number(mistoNotaEntregue.value) - Number(mistoDinheiro.value || 0)
    return diff > 0 ? diff : 0
  }
  return 0
})

const autoAjustarTpa = () => {
  const din = Number(mistoDinheiro.value || 0)
  mistoTpa.value = Math.max(0, totalVenda.value - din)
}

// Sincronizar automaticamente quando a quantidade ou itens do carrinho forem alterados
watch(totalVenda, (novoTotal) => {
  if (formaPagamento.value === 'MISTO') {
    const din = Number(mistoDinheiro.value || 0)
    mistoTpa.value = Math.max(0, novoTotal - din)
  }
})

// Resetar todos os campos de pagamento quando o carrinho for limpo após a venda
watch(() => props.carrinho.length, (novoTamanho) => {
  if (novoTamanho === 0) {
    valorEntregue.value = null
    mistoDinheiro.value = null
    mistoTpa.value = null
    mistoNotaEntregue.value = null
    formaPagamento.value = 'DINHEIRO'
    canalVenda.value = 'BALCAO'
    tipoEntrega.value = 'BALCAO'
    taxaEntrega.value = 0
    enderecoEntrega.value = ''
    descontoVenda.value = 0
  }
})

const selecionarFormaPagamento = (forma) => {
  formaPagamento.value = forma
  if (forma === 'MISTO') {
    // Inicializa: 0 em dinheiro e o total no TPA para a conta fechar de imediato
    mistoDinheiro.value = 0
    mistoTpa.value = totalVenda.value
    mistoNotaEntregue.value = null
  }
}

const onMistoDinheiroInput = () => {
  if (mistoDinheiro.value === '' || mistoDinheiro.value === null) {
    mistoTpa.value = totalVenda.value
    return
  }
  const din = Number(mistoDinheiro.value)
  if (din >= 0 && din <= totalVenda.value) {
    mistoTpa.value = totalVenda.value - din
  }
}

const onMistoTpaInput = () => {
  if (mistoTpa.value === '' || mistoTpa.value === null) {
    mistoDinheiro.value = totalVenda.value
    return
  }
  const tpa = Number(mistoTpa.value)
  if (tpa >= 0 && tpa <= totalVenda.value) {
    mistoDinheiro.value = totalVenda.value - tpa
  }
}

const totalMistoDigitado = computed(() => {
  return Number(mistoDinheiro.value || 0) + Number(mistoTpa.value || 0)
})

const diferencaMisto = computed(() => {
  return totalVenda.value - totalMistoDigitado.value
})

const mistoValido = computed(() => {
  if (formaPagamento.value !== 'MISTO') return true
  const din = Number(mistoDinheiro.value || 0)
  const tpa = Number(mistoTpa.value || 0)
  return din >= 0 && tpa >= 0 && (din + tpa) === totalVenda.value
})

const statusMistoTexto = computed(() => {
  const diff = totalVenda.value - totalMistoDigitado.value
  if (diff === 0) return '✓ Total 100% Batido'
  if (diff > 0) return `Faltam ${formatKz(diff)}`
  return `Ultrapassou em ${formatKz(Math.abs(diff))}`
})

const inputBuscaRef = ref(null)

const adicionarProdutoComSom = (prod) => {
  if (prod.stock_atual <= 0) return
  tocarBeepScanner()
  emit('add-to-cart', prod)
}

// Atalho rápido de leitor de código de barras
const onBuscaKeydown = (e) => {
  if (e.key === 'Enter' && busca.value.trim()) {
    const termo = busca.value.trim().toLowerCase()
    const match = props.produtos.find(p => 
      (p.codigo_barras && p.codigo_barras.toLowerCase() === termo) ||
      p.nome.toLowerCase() === termo
    )
    if (match && match.stock_atual > 0) {
      tocarBeepScanner()
      emit('add-to-cart', match)
      busca.value = ''
    }
  }
}

// Atalhos Globais de Teclado Profissional
const handleGlobalKeydown = (e) => {
  // Ignorar se o utilizador estiver num modal ou se o caixa estiver fechado
  if (!props.caixaStatus?.aberto) return

  if (e.key === 'F2') {
    e.preventDefault()
    inputBuscaRef.value?.focus()
    inputBuscaRef.value?.select()
  } else if (e.key === 'F4') {
    e.preventDefault()
    selecionarFormaPagamento('DINHEIRO')
  } else if (e.key === 'F5') {
    // Evitar recarregar a página do browser durante a venda
    e.preventDefault()
    selecionarFormaPagamento('TPA')
  } else if (e.key === 'F8') {
    e.preventDefault()
    selecionarFormaPagamento('MISTO')
  } else if (e.key === 'F9' || (e.ctrlKey && e.key === 'Enter')) {
    e.preventDefault()
    if (props.carrinho.length > 0) {
      concluirVendaClicada()
    }
  }
}

onMounted(() => {
  window.addEventListener('keydown', handleGlobalKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleGlobalKeydown)
})

const concluirVendaClicada = () => {
  if (props.carrinho.length === 0) return

  const extrasCanalDelivery = {
    desconto: Math.max(0, Number(descontoVenda.value || 0)),
    canal_venda: canalVenda.value,
    tipo_entrega: tipoEntrega.value,
    taxa_entrega: tipoEntrega.value === 'DELIVERY' ? Number(taxaEntrega.value || 0) : 0,
    endereco_entrega: tipoEntrega.value === 'DELIVERY' ? enderecoEntrega.value.trim() : null
  }

  if (formaPagamento.value === 'MISTO') {
    const din = Number(mistoDinheiro.value || 0)
    const tpa = Number(mistoTpa.value || 0)
    if ((din + tpa) !== totalVenda.value) {
      toast.warning(`A soma de Dinheiro (${formatKz(din)}) e TPA (${formatKz(tpa)}) tem de ser rigorosamente igual a ${formatKz(totalVenda.value)}.`)
      return
    }

    const notaEntregue = Number(mistoNotaEntregue.value || din)
    if (notaEntregue < din) {
      toast.warning(`A nota entregue (${formatKz(notaEntregue)}) não pode ser inferior ao valor a pagar em dinheiro (${formatKz(din)}).`)
      return
    }

    const troco = trocoMistoCalculado.value

    emit('finalizar-venda', {
      forma_pagamento: 'MISTO',
      valor_dinheiro: din,
      valor_tpa: tpa,
      valor_entregue: tpa + notaEntregue,
      troco: troco,
      ...extrasCanalDelivery
    })
    // Resetar campos após venda
    mistoDinheiro.value = null
    mistoTpa.value = null
    mistoNotaEntregue.value = null
    formaPagamento.value = 'DINHEIRO'
  } else {
    emit('finalizar-venda', {
      forma_pagamento: formaPagamento.value,
      valor_entregue: Number(valorEntregue.value || totalVenda.value),
      troco: trocoCalculado.value,
      ...extrasCanalDelivery
    })
    valorEntregue.value = null
    formaPagamento.value = 'DINHEIRO'
  }
}

const categorias = computed(() => {
  const set = new Set(props.produtos.map(p => p.categoria_nome || 'Geral'))
  return ['TODAS', ...Array.from(set)]
})

const produtosFiltrados = computed(() => {
  return props.produtos.filter(p => {
    const matchBusca = p.nome.toLowerCase().includes(busca.value.toLowerCase()) || 
                       (p.codigo_barras && p.codigo_barras.toLowerCase().includes(busca.value.toLowerCase()))
    const matchCat = categoriaAtiva.value === 'TODAS' || p.categoria_nome === categoriaAtiva.value
    return matchBusca && matchCat
  })
})
</script>

<template>
  <div class="max-w-7xl mx-auto px-3 sm:px-6 py-4">

    <!-- Se o Caixa estiver Fechado -->
    <div v-if="!caixaStatus?.aberto" class="bg-slate-900 border border-amber-500/30 rounded-2xl p-8 text-center max-w-lg mx-auto my-12 shadow-xl shadow-amber-500/5">
      <div class="w-16 h-16 bg-amber-500/10 border border-amber-500/20 text-amber-400 rounded-2xl flex items-center justify-center text-3xl mx-auto mb-4">
        🔒
      </div>
      <h2 class="text-xl font-black text-white mb-2">Caixa Encerrado</h2>
      <p class="text-sm text-slate-400 mb-6">
        Para iniciar o turno e registar vendas no balcão, informe o fundo de troco inicial e abra a sessão.
      </p>

      <div class="bg-slate-950 p-4 rounded-xl border border-slate-800 mb-6 text-left">
        <label class="block text-xs font-semibold text-slate-400 mb-2">Fundo de Maneio / Troco Inicial (Kz)</label>
        <div class="relative">
          <input 
            type="number" 
            v-model="valorFundoAbertura" 
            class="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-lg font-bold text-white focus:outline-none focus:border-emerald-500"
          />
          <span class="absolute right-3 top-3.5 text-xs text-slate-500 font-bold">KZ</span>
        </div>
      </div>

      <button
        @click="emit('abrir-caixa', valorFundoAbertura)"
        class="w-full py-3.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl transition-all shadow-lg shadow-emerald-500/20 active:scale-98"
      >
        ABRIR CAIXA E COMEÇAR
      </button>
    </div>

    <!-- Interface Ativa do Balcão -->
    <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      
      <!-- Coluna da Esquerda: Catálogo de Produtos (8 cols) -->
      <div class="lg:col-span-8 flex flex-col gap-4">
        
        <!-- Barra de Atalhos Rápidos de Teclado Profissional -->
        <div class="hidden sm:flex items-center justify-between text-[11px] text-slate-400 bg-slate-900/60 border border-slate-800/80 px-3 py-1.5 rounded-xl font-mono">
          <div class="flex items-center gap-3">
            <span class="flex items-center gap-1"><kbd class="bg-slate-800 px-1.5 py-0.5 rounded text-emerald-400 font-bold border border-slate-700">F2</kbd> Pesquisar</span>
            <span class="flex items-center gap-1"><kbd class="bg-slate-800 px-1.5 py-0.5 rounded text-emerald-400 font-bold border border-slate-700">F4</kbd> Dinheiro</span>
            <span class="flex items-center gap-1"><kbd class="bg-slate-800 px-1.5 py-0.5 rounded text-emerald-400 font-bold border border-slate-700">F5</kbd> TPA</span>
            <span class="flex items-center gap-1"><kbd class="bg-slate-800 px-1.5 py-0.5 rounded text-emerald-400 font-bold border border-slate-700">F8</kbd> Misto</span>
            <span class="flex items-center gap-1"><kbd class="bg-slate-800 px-1.5 py-0.5 rounded text-emerald-400 font-bold border border-slate-700">F9</kbd> Concluir</span>
          </div>
          <span class="text-[10px] text-slate-500 italic">⌨️ Modo Caixa Rápido</span>
        </div>

        <!-- Barra de Busca e Atalhos de Operação do Balcão -->
        <div class="flex flex-col sm:flex-row gap-2.5">
          <div class="relative flex-1 flex gap-1.5">
            <div class="relative flex-1">
              <span class="absolute left-3.5 top-3 text-slate-500 text-sm">🔍</span>
              <input 
                ref="inputBuscaRef"
                v-model="busca"
                @keydown="onBuscaKeydown"
                type="text" 
                placeholder="Pesquisar produto ou ler código de barras (F2 / Enter)..." 
                class="w-full bg-slate-900 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
              />
            </div>
            <button
              type="button"
              @click="isScannerOpen = true"
              class="px-3 py-2 bg-slate-900 hover:bg-slate-800 border border-slate-800 hover:border-emerald-500/40 rounded-xl text-sm text-emerald-400 transition-all active:scale-95 shrink-0"
              title="Ler Código de Barras pela Câmara"
            >
              📷
            </button>
          </div>
          <div class="flex items-center gap-1.5 flex-wrap">
            <button
              @click="emit('abrir-modal-novo-produto')"
              class="px-3 py-2 bg-emerald-500/10 hover:bg-emerald-500 text-emerald-400 hover:text-slate-950 text-xs font-bold rounded-xl border border-emerald-500/20 flex items-center gap-1 transition-all shadow-sm active:scale-95"
              title="Registar novo produto ou categoria no sistema"
            >
              ➕ Artigo / Catálogo
            </button>
            <button
              @click="emit('abrir-modal-stock')"
              class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-300 rounded-xl border border-slate-700 flex items-center gap-1 transition-all shadow-sm active:scale-95"
              title="Dar entrada de stock"
            >
              📦 Abastecer
            </button>
            <button
              @click="emit('abrir-modal-sangria')"
              class="px-3 py-2 bg-amber-500/10 hover:bg-amber-500 text-amber-400 hover:text-slate-950 text-xs font-bold rounded-xl border border-amber-500/20 flex items-center gap-1 transition-all shadow-sm active:scale-95"
              title="Registar saída ou despesa de dinheiro da gaveta"
            >
              💸 Saída de Caixa
            </button>
            <button
              @click="emit('abrir-historico')"
              class="px-3 py-2 bg-blue-500/10 hover:bg-blue-500 text-blue-400 hover:text-white text-xs font-bold rounded-xl border border-blue-500/20 flex items-center gap-1 transition-all shadow-sm active:scale-95"
              title="Ver histórico de vendas do turno"
            >
              📜 Histórico
            </button>
          </div>
        </div>

        <!-- Filtro por Categorias -->
        <div class="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none">
          <button
            v-for="cat in categorias"
            :key="cat"
            @click="categoriaAtiva = cat"
            class="px-3.5 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition-all"
            :class="categoriaAtiva === cat 
              ? 'bg-emerald-500 text-slate-950 font-black' 
              : 'bg-slate-900 text-slate-400 border border-slate-800 hover:text-white'"
          >
            {{ cat }}
          </button>
        </div>

        <!-- Grid de Produtos -->
        <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
          <div 
            v-for="prod in produtosFiltrados" 
            :key="prod.id"
            @click="adicionarProdutoComSom(prod)"
            class="group bg-slate-900 border border-slate-800 hover:border-emerald-500/50 rounded-2xl p-3.5 transition-all cursor-pointer flex flex-col justify-between hover:shadow-lg hover:shadow-emerald-500/5 active:scale-95"
            :class="prod.stock_atual <= 0 ? 'opacity-50 pointer-events-none' : ''"
          >
            <div>
              <div class="flex items-start justify-between gap-1 mb-2">
                <span class="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                  {{ prod.categoria_nome }}
                </span>
                <div class="flex items-center gap-1">
                  <!-- Botão de Editar para o Dono -->
                  <button 
                    v-if="props.isDono"
                    @click.stop="emit('abrir-modal-editar-produto', prod)"
                    class="w-6 h-6 rounded bg-slate-800 hover:bg-amber-500 hover:text-slate-950 text-slate-400 flex items-center justify-center text-[10px] transition-colors"
                    title="Editar Preço e Detalhes"
                  >
                    ✏️
                  </button>
                  <span 
                    class="text-[10px] sm:text-[11px] font-bold px-1.5 py-0.5 rounded transition-colors"
                    :class="prod.stock_atual <= 0 
                      ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40' 
                      : (prod.stock_atual <= (prod.stock_minimo || 5)
                        ? 'bg-amber-500/15 text-amber-400 border border-amber-500/30'
                        : 'bg-slate-800 text-slate-300')"
                  >
                    {{ prod.stock_atual <= 0 ? 'Esgotado' : (prod.stock_atual <= (prod.stock_minimo || 5) ? `⚠️ ${prod.stock_atual} un` : `${prod.stock_atual} un`) }}
                  </span>
                </div>
              </div>
              <div v-if="prod.imagem_url" class="mb-2.5 -mx-1 -mt-1 rounded-xl overflow-hidden bg-slate-950 h-24 border border-slate-800/80 relative">
                <img :src="prod.imagem_url" :alt="prod.nome" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
                <span v-if="prod.video_url" class="absolute bottom-1 right-1 px-1.5 py-0.5 rounded-md bg-pink-600/90 text-white text-[9px] font-black shadow">🎬 Vídeo</span>
              </div>
              <div v-else-if="prod.video_url" class="mb-1.5 inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-pink-500/15 border border-pink-500/30 text-pink-300 text-[9px] font-black">
                🎬 Com Vídeo
              </div>
              <h3 class="font-bold text-sm text-slate-100 group-hover:text-emerald-400 transition-colors line-clamp-2">
                {{ prod.nome }}
              </h3>
            </div>

            <div class="mt-4 pt-2 border-t border-slate-800/80 flex items-center justify-between">
              <div class="flex items-baseline gap-1.5 flex-wrap">
                <span class="font-black text-sm text-emerald-400">
                  {{ formatKz(precoUnitarioEfetivo(prod)) }}
                </span>
                <span v-if="prod.preco_promocional && prod.preco_promocional < prod.preco_venda" class="text-[10px] text-slate-500 line-through">
                  {{ formatKz(prod.preco_venda) }}
                </span>
              </div>
              <span class="w-7 h-7 rounded-lg bg-emerald-500/10 group-hover:bg-emerald-500 text-emerald-400 group-hover:text-slate-950 flex items-center justify-center font-bold text-sm transition-all">
                +
              </span>
            </div>
          </div>
        </div>

      </div>

      <!-- Coluna da Direita: Carrinho e Caixa de Pagamento (4 cols) -->
      <div class="lg:col-span-4 flex flex-col">
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex flex-col h-full sticky top-20 shadow-xl">
          
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div class="flex items-center gap-2">
              <h2 class="font-black text-sm text-white">Carrinho Atual</h2>
              <span class="text-xs bg-slate-800 px-2 py-0.5 rounded-full font-bold text-slate-400">
                {{ carrinho.length }}
              </span>
            </div>
            <button 
              v-if="carrinho.length > 0"
              @click="emit('clear-cart')"
              class="text-xs text-rose-400 hover:underline font-semibold"
            >
              Limpar
            </button>
          </div>

          <!-- Lista de Itens do Carrinho -->
          <div class="flex-1 overflow-y-auto py-3 space-y-2.5 max-h-[300px]">
            <div v-if="carrinho.length === 0" class="py-12 text-center text-slate-500 text-xs">
              Toque nos produtos à esquerda para adicionar à venda.
            </div>

            <div 
              v-for="item in carrinho" 
              :key="item.produto.id"
              class="bg-slate-950 border border-slate-800/80 rounded-xl p-2.5 flex items-center justify-between gap-2"
            >
              <div class="flex-1 min-w-0">
                <h4 class="font-bold text-xs text-slate-200 truncate">{{ item.produto.nome }}</h4>
                <div class="text-[11px] text-slate-400">
                  {{ formatKz(item.produto.preco_venda) }} × {{ item.quantidade }} = 
                  <strong class="text-emerald-400 font-bold">{{ formatKz(item.produto.preco_venda * item.quantidade) }}</strong>
                </div>
              </div>

              <!-- Controles de Quantidade -->
              <div class="flex items-center gap-1.5 bg-slate-900 border border-slate-700 rounded-lg p-1">
                <button 
                  @click="emit('update-cart-qty', item.produto.id, item.quantidade - 1)"
                  class="w-6 h-6 rounded bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs flex items-center justify-center active:scale-95"
                >
                  -
                </button>
                <span class="text-xs font-black px-1 text-white">{{ item.quantidade }}</span>
                <button 
                  @click="emit('update-cart-qty', item.produto.id, item.quantidade + 1)"
                  class="w-6 h-6 rounded bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs flex items-center justify-center active:scale-95"
                  :disabled="item.quantidade >= item.produto.stock_atual"
                >
                  +
                </button>
              </div>

              <!-- Remover Item -->
              <button 
                @click="emit('remove-from-cart', item.produto.id)"
                class="text-slate-500 hover:text-rose-400 p-1 text-xs"
              >
                ✕
              </button>
            </div>
          </div>

          <!-- Total & Forma de Pagamento -->
          <div class="pt-3 border-t border-slate-800 space-y-3">
            
            <div>
              <label class="block text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-1.5">
                Forma de Pagamento
              </label>
              <div class="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  @click="selecionarFormaPagamento('DINHEIRO')"
                  class="py-2 px-2 rounded-lg text-xs font-bold border transition-all flex items-center justify-center gap-1"
                  :class="formaPagamento === 'DINHEIRO' 
                    ? 'bg-emerald-500/10 border-emerald-500 text-emerald-400' 
                    : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  💵 Dinheiro
                </button>
                <button
                  type="button"
                  @click="selecionarFormaPagamento('TPA')"
                  class="py-2 px-2 rounded-lg text-xs font-bold border transition-all flex items-center justify-center gap-1"
                  :class="formaPagamento === 'TPA' 
                    ? 'bg-emerald-500/10 border-emerald-500 text-emerald-400' 
                    : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  💳 TPA
                </button>
                <button
                  type="button"
                  @click="selecionarFormaPagamento('EXPRESS')"
                  class="py-2 px-2 rounded-lg text-xs font-bold border transition-all flex items-center justify-center gap-1"
                  :class="formaPagamento === 'EXPRESS' 
                    ? 'bg-emerald-500/10 border-emerald-500 text-emerald-400' 
                    : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  📱 MCX Express
                </button>
                <button
                  type="button"
                  @click="selecionarFormaPagamento('TRANSFERENCIA')"
                  class="py-2 px-2 rounded-lg text-xs font-bold border transition-all flex items-center justify-center gap-1"
                  :class="formaPagamento === 'TRANSFERENCIA' 
                    ? 'bg-emerald-500/10 border-emerald-500 text-emerald-400' 
                    : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  🏦 Transf.
                </button>
                <button
                  type="button"
                  @click="selecionarFormaPagamento('MISTO')"
                  class="col-span-2 py-2 px-2 rounded-lg text-xs font-bold border transition-all flex items-center justify-center gap-1.5"
                  :class="formaPagamento === 'MISTO' 
                    ? 'bg-amber-500/10 border-amber-500 text-amber-400' 
                    : 'bg-slate-950 border-slate-800 text-slate-400'"
                >
                  🔀 Misto (Dinheiro + TPA)
                </button>
              </div>
            </div>

            <!-- Calculadora de Troco para Dinheiro Vivo -->
            <div v-if="formaPagamento === 'DINHEIRO'" class="bg-slate-950 p-2.5 rounded-xl border border-slate-800 space-y-2">
              <div class="flex items-center justify-between gap-2">
                <label class="text-[11px] font-bold text-slate-400">Valor Entregue (Kz):</label>
                <input 
                  type="number"
                  v-model="valorEntregue"
                  :placeholder="String(totalVenda)"
                  class="w-32 bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1 text-xs text-right font-bold text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <!-- Botões Rápidos de Cédulas de Angola (Kwanza) -->
              <div class="pt-1 flex items-center gap-1.5 flex-wrap">
                <button
                  type="button"
                  @click="valorEntregue = totalVenda"
                  class="px-2 py-1 rounded bg-slate-900 hover:bg-slate-800 text-[10px] font-bold text-emerald-400 border border-slate-700 transition-all active:scale-95"
                  title="Pagamento exato da conta"
                >
                  Exato
                </button>
                <button
                  v-for="cedula in [500, 1000, 2000, 5000, 10000]"
                  :key="cedula"
                  type="button"
                  @click="valorEntregue = cedula"
                  class="px-2 py-1 rounded bg-slate-900 hover:bg-slate-800 text-[10px] font-bold text-slate-300 border border-slate-700 transition-all active:scale-95"
                  :title="`Cédula de ${cedula.toLocaleString('pt-AO')} Kz`"
                >
                  {{ cedula.toLocaleString('pt-AO') }}
                </button>
              </div>

              <div v-if="valorEntregue && trocoCalculado > 0" class="flex items-center justify-between text-xs pt-1 border-t border-slate-800">
                <span class="text-amber-400 font-bold">Troco a Devolver:</span>
                <span class="text-sm font-black text-amber-400">{{ formatKz(trocoCalculado) }}</span>
              </div>
            </div>

            <!-- Divisão de Pagamento Misto -->
            <div v-if="formaPagamento === 'MISTO'" class="bg-slate-950 p-3 rounded-xl border border-slate-800 space-y-2.5">
              <div class="flex items-center justify-between text-[11px] text-slate-400 font-semibold">
                <span>Divida o total ({{ formatKz(totalVenda) }}):</span>
                <button 
                  v-if="!mistoValido"
                  type="button"
                  @click="autoAjustarTpa"
                  class="px-2 py-0.5 rounded bg-blue-500/20 hover:bg-blue-500 text-blue-300 hover:text-white text-[10px] font-bold transition-all flex items-center gap-1 active:scale-95"
                  title="Ajustar TPA automaticamente para fechar a conta"
                >
                  ⚡ Auto-Ajustar TPA
                </button>
              </div>

              <!-- Dinheiro e TPA -->
              <div class="flex items-center justify-between gap-2">
                <label class="text-[11px] font-bold text-slate-300">💵 Dinheiro (Kz):</label>
                <input 
                  type="number"
                  v-model="mistoDinheiro"
                  @input="onMistoDinheiroInput"
                  placeholder="0"
                  class="w-32 bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-right font-bold text-emerald-400 focus:outline-none focus:border-emerald-500"
                />
              </div>
              <div class="flex items-center justify-between gap-2">
                <label class="text-[11px] font-bold text-slate-300">💳 TPA / Cartão (Kz):</label>
                <input 
                  type="number"
                  v-model="mistoTpa"
                  @input="onMistoTpaInput"
                  placeholder="0"
                  class="w-32 bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-right font-bold text-blue-400 focus:outline-none focus:border-blue-500"
                />
              </div>

              <!-- Nota entregue para cálculo de troco (se cliente deu nota maior) -->
              <div v-if="mistoValido && Number(mistoDinheiro || 0) > 0" class="pt-2 border-t border-slate-800/80 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[10px] text-slate-400 font-semibold">Nota entregue em dinheiro:</span>
                  <input 
                    type="number"
                    v-model="mistoNotaEntregue"
                    :placeholder="String(mistoDinheiro)"
                    class="w-28 bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-xs text-right font-bold text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>
                <div class="flex items-center gap-1.5 flex-wrap pt-0.5">
                  <button
                    type="button"
                    @click="mistoNotaEntregue = Number(mistoDinheiro)"
                    class="px-2 py-0.5 rounded bg-slate-900 hover:bg-slate-800 text-[10px] font-bold text-emerald-400 border border-slate-700 active:scale-95"
                  >
                    Exato
                  </button>
                  <button
                    v-for="cedula in [1000, 2000, 5000, 10000]"
                    :key="cedula"
                    type="button"
                    @click="mistoNotaEntregue = cedula"
                    class="px-2 py-0.5 rounded bg-slate-900 hover:bg-slate-800 text-[10px] font-bold text-slate-300 border border-slate-700 active:scale-95"
                  >
                    {{ cedula.toLocaleString('pt-AO') }}
                  </button>
                </div>
                <div v-if="trocoMistoCalculado > 0" class="flex items-center justify-between text-xs pt-1 border-t border-slate-800">
                  <span class="text-amber-400 font-bold">Troco a Devolver:</span>
                  <span class="text-xs font-black text-amber-400">{{ formatKz(trocoMistoCalculado) }}</span>
                </div>
              </div>

              <!-- Indicador de Validação Rígida -->
              <div class="pt-2 border-t border-slate-800 text-[11px] flex items-center justify-between">
                <span class="text-slate-400">Soma: <strong>{{ formatKz(totalMistoDigitado) }}</strong></span>
                <div class="flex items-center gap-1.5">
                  <button 
                    v-if="!mistoValido"
                    type="button"
                    @click="autoAjustarTpa"
                    class="px-2 py-0.5 rounded bg-amber-500/20 hover:bg-amber-500 text-amber-300 hover:text-slate-950 text-[10px] font-bold transition-all active:scale-95"
                    title="Ajustar automaticamente"
                  >
                    ⚡ Ajustar
                  </button>
                  <span 
                    class="font-black text-[11px] px-2 py-0.5 rounded"
                    :class="mistoValido 
                      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' 
                      : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'"
                  >
                    {{ statusMistoTexto }}
                  </span>
                </div>
              </div>
            </div>

            <!-- Canal de Venda & Delivery (Opcional) -->
            <div class="bg-slate-950 p-2.5 rounded-xl border border-slate-800 space-y-2">
              <div class="flex items-center justify-between gap-1">
                <span class="text-[10px] font-bold text-slate-400 uppercase">Origem:</span>
                <div class="flex items-center gap-1">
                  <button
                    v-for="c in [{ id: 'BALCAO', lbl: '🏪 Balcão' }, { id: 'INSTAGRAM', lbl: '📸 Insta' }, { id: 'WHATSAPP', lbl: '💬 Zap' }]"
                    :key="c.id"
                    type="button"
                    @click="canalVenda = c.id"
                    class="px-2 py-0.5 rounded-lg text-[10px] font-bold border transition-all"
                    :class="canalVenda === c.id ? 'bg-purple-500/20 border-purple-500 text-purple-300' : 'bg-slate-900 border-slate-800 text-slate-400'"
                  >
                    {{ c.lbl }}
                  </button>
                </div>
              </div>

              <div class="flex items-center justify-between gap-2 pt-1 border-t border-slate-800/60">
                <label class="flex items-center gap-1.5 text-[11px] font-bold text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    :checked="tipoEntrega === 'DELIVERY'"
                    @change="tipoEntrega = $event.target.checked ? 'DELIVERY' : 'BALCAO'"
                    class="accent-emerald-500 rounded"
                  />
                  🛵 Entrega / Motoqueiro
                </label>
                <div v-if="tipoEntrega === 'DELIVERY'" class="flex items-center gap-1">
                  <span class="text-[10px] text-slate-400">Taxa:</span>
                  <input
                    type="number"
                    v-model="taxaEntrega"
                    placeholder="1500"
                    class="w-20 bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-[11px] text-right font-bold text-amber-400 focus:outline-none"
                  />
                </div>
              </div>

              <input
                v-if="tipoEntrega === 'DELIVERY'"
                type="text"
                v-model="enderecoEntrega"
                placeholder="Bairro / Referência de entrega (ex: Kilamba, Bloco B...)"
                class="w-full bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px] text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
              />

              <!-- Desconto Rápido (Opcional) -->
              <div class="flex items-center justify-between gap-2 pt-1 border-t border-slate-800/60">
                <span class="text-[10px] font-bold text-rose-300">🏷️ Desconto (Kz):</span>
                <input
                  type="number"
                  min="0"
                  v-model="descontoVenda"
                  placeholder="0"
                  class="w-24 bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-[11px] text-right font-bold text-rose-300 focus:outline-none focus:border-rose-500"
                />
              </div>
            </div>

            <!-- Somatório Final -->
            <div class="bg-slate-950 p-3 rounded-xl border border-slate-800 flex items-center justify-between">
              <span class="text-xs text-slate-400 font-semibold">Total a Pagar:</span>
              <span class="text-xl font-black text-emerald-400">
                {{ formatKz(totalVenda) }}
              </span>
            </div>

            <!-- Botão de Ação -->
            <button
              :disabled="carrinho.length === 0 || !mistoValido"
              @click="concluirVendaClicada"
              class="w-full py-3.5 rounded-xl font-black text-sm tracking-wide transition-all shadow-lg active:scale-98"
              :class="(carrinho.length > 0 && mistoValido) 
                ? 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-emerald-500/20 cursor-pointer' 
                : 'bg-slate-800 text-slate-600 cursor-not-allowed'"
            >
              CONCLUIR VENDA ({{ formatKz(totalVenda) }})
            </button>

          </div>

        </div>
      </div>

    </div>

    <!-- Modal Scanner Código de Barras pela Câmara -->
    <BarcodeScannerModal
      :isOpen="isScannerOpen"
      @close="isScannerOpen = false"
      @codigo-lido="onCodigoLidoCamara"
    />

  </div>
</template>
