<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { analisarVideoUrl } from '../utils/toast'
import RegistarLojaModal from './RegistarLojaModal.vue'

const emit = defineEmits(['login-sucesso', 'conta-bloqueada'])

const isRegistarLojaOpen = ref(false)

const precoEfetivo = (prod) => {
  return (prod.preco_promocional && prod.preco_promocional > 0 && prod.preco_promocional < prod.preco_venda)
    ? prod.preco_promocional
    : prod.preco_venda
}

const percentualDesconto = (prod) => {
  if (!prod.preco_promocional || prod.preco_promocional >= prod.preco_venda) return 0
  return Math.round(((prod.preco_venda - prod.preco_promocional) / prod.preco_venda) * 100)
}

const username = ref('')
const password = ref('')
const mostrarSenha = ref(false)
const erro = ref('')
const loading = ref(false)

// Vitrine Pública (Lojas & Produtos em Destaque)
const lojasPublicas = ref([])
const produtosPublicos = ref([])
const loadingVitrine = ref(true)
const lojaSelecionadaId = ref('TODAS')
const buscaVitrine = ref('')
const produtoVideoAberto = ref(null)

const destaques = [
  {
    icone: '🛡️',
    titulo: 'Fecho Cego Anti-Roubo',
    desc: 'O operador conta a gaveta sem ver o total do sistema. Qualquer quebra vai direto ao WhatsApp do Dono.'
  },
  {
    icone: '⚡',
    titulo: 'Balcão POS Ultrarrápido',
    desc: 'Dinheiro, TPA, Multicaixa Express, pagamento Misto, talão térmico e leitor por câmara.'
  },
  {
    icone: '🎬',
    titulo: 'Catálogo Online + Vídeos',
    desc: 'Link na Bio com fotos, vídeos estilo Reels, stock real do balcão e pedidos prontos no WhatsApp.'
  },
  {
    icone: '📊',
    titulo: 'Lucro Real, Fiado & Delivery',
    desc: 'Gráficos por período, controlo de sinais/fiado, despesas fixas e gestão de entregas por motoqueiro.'
  }
]

const formatKz = (val) => Number(val || 0).toLocaleString('pt-AO') + ' Kz'

const ehVideoNativo = (url) => {
  if (!url) return false
  return url.startsWith('data:video/') || /\.(mp4|webm|ogg|mov)(\?.*)?$/i.test(url.trim())
}

const videoInfoAtual = computed(() => {
  if (!produtoVideoAberto.value?.video_url) return null
  return analisarVideoUrl(produtoVideoAberto.value.video_url)
})

const carregarMarketplace = async () => {
  try {
    loadingVitrine.value = true
    const res = await axios.get('/api/marketplace')
    lojasPublicas.value = res.data?.lojas || []
    produtosPublicos.value = res.data?.produtos || []
  } catch (e) {
    // Silencioso caso o backend esteja a acordar
  } finally {
    loadingVitrine.value = false
  }
}

const produtosVitrineFiltrados = computed(() => {
  return produtosPublicos.value.filter(p => {
    const matchLoja = lojaSelecionadaId.value === 'TODAS' || p.loja_id === lojaSelecionadaId.value
    const termo = buscaVitrine.value.trim().toLowerCase()
    const matchBusca = !termo ||
      p.nome.toLowerCase().includes(termo) ||
      p.loja_nome.toLowerCase().includes(termo) ||
      (p.categoria_nome && p.categoria_nome.toLowerCase().includes(termo))
    return matchLoja && matchBusca
  })
})

const pedirProdutoWhatsApp = (prod) => {
  const tel = (prod.loja_whatsapp || '244935145471').replace(/\D/g, '')
  const telFinal = tel.startsWith('244') ? tel : `244${tel}`
  const msg = `Olá *${prod.loja_nome}*! 👋\nVi o artigo *${prod.nome}* (${formatKz(prod.preco_venda)}) na vitrine do KumbuControl e gostaria de comprar/reservar. Ainda está disponível?`
  window.open(`https://wa.me/${telFinal}?text=${encodeURIComponent(msg)}`, '_blank')
}

const pedirTesteWhatsApp = () => {
  const msg = 'Olá Equipa KumbuControl! Vi o sistema e gostaria de pedir um teste gratuito para a minha loja.'
  window.open(`https://wa.me/244935145471?text=${encodeURIComponent(msg)}`, '_blank')
}

const irParaVitrine = () => {
  const el = document.getElementById('vitrine-lojas')
  if (el) el.scrollIntoView({ behavior: 'smooth' })
}

const fazerLogin = async () => {
  if (!username.value.trim() || !password.value) {
    erro.value = 'Por favor, informe o utilizador e a palavra-passe.'
    return
  }

  try {
    loading.value = true
    erro.value = ''
    
    const res = await axios.post('/api/auth/login', {
      username: username.value.trim(),
      password: password.value
    })

    const { token, usuario } = res.data
    localStorage.setItem('kumbu_token', token)
    localStorage.setItem('kumbu_user', JSON.stringify(usuario))
    
    emit('login-sucesso', usuario)
  } catch (err) {
    if (err.response && err.response.data && (err.response.data.codigo === 'CONTA_EXPIRADA' || err.response.data.codigo === 'CONTA_SUSPENSA')) {
      emit('conta-bloqueada', {
        codigo: err.response.data.codigo,
        empresaNome: err.response.data.empresa_nome,
        mensagem: err.response.data.erro
      })
      return
    }
    if (err.response && err.response.data && err.response.data.erro) {
      erro.value = err.response.data.erro
    } else {
      erro.value = 'Falha ao autenticar. Verifique a sua conexão com a internet.'
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  carregarMarketplace()
})
</script>

<template>
  <div class="min-h-screen bg-slate-950 text-slate-100 relative overflow-x-hidden flex flex-col">
    
    <!-- Fundo Decorativo Animado (Glows Esmeralda, Teal & Roxo + Grelha Subtil) -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden">
      <div class="animate-float-slow absolute -top-32 -left-32 w-[440px] h-[440px] rounded-full bg-emerald-500/12 blur-[120px]"></div>
      <div class="animate-float-reverse absolute top-1/3 -right-32 w-[400px] h-[400px] rounded-full bg-teal-500/10 blur-[120px]"></div>
      <div class="animate-float-slow absolute -bottom-32 left-1/3 w-[380px] h-[380px] rounded-full bg-purple-600/12 blur-[120px]"></div>
      <div
        class="absolute inset-0 opacity-[0.04]"
        style="background-image: linear-gradient(to right, #94a3b8 1px, transparent 1px), linear-gradient(to bottom, #94a3b8 1px, transparent 1px); background-size: 40px 40px;"
      ></div>
    </div>

    <!-- Barra Superior Minimalista -->
    <header class="relative z-20 w-full max-w-6xl mx-auto px-5 pt-5 pb-2 flex items-center justify-between gap-2 animate-fade-up">
      <div class="flex items-center gap-2.5">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-300 flex items-center justify-center font-black text-xl text-slate-950 shadow-lg shadow-emerald-500/25">
          K
        </div>
        <div>
          <div class="flex items-center gap-1.5">
            <span class="text-base font-black tracking-tight text-white">KumbuControl</span>
            <span class="text-[9px] uppercase font-black px-1.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
              AO
            </span>
          </div>
          <span class="text-[10px] text-slate-400 block -mt-0.5">Gestão Comercial & Social Commerce</span>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <button
          type="button"
          @click="irParaVitrine"
          class="px-3 py-1.5 rounded-xl bg-slate-900/90 hover:bg-slate-800 text-slate-200 border border-slate-800 hover:border-teal-500/40 text-xs font-bold transition-all active:scale-95 flex items-center gap-1.5"
        >
          <span>🛍️</span>
          <span class="hidden sm:inline">Ver Lojas & Produtos</span>
          <span class="sm:hidden">Lojas</span>
        </button>

        <span class="hidden md:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-900/80 border border-slate-800 text-[11px] font-semibold text-slate-300">
          <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          Online • v3.2
        </span>

        <button
          type="button"
          @click="isRegistarLojaOpen = true"
          class="px-3.5 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black transition-all active:scale-95 shadow-md shadow-emerald-500/20"
        >
          🚀 Criar Loja Grátis
        </button>
      </div>
    </header>

    <!-- SECÇÃO 1: HERO + LOGIN (Split-Screen) -->
    <section class="relative z-10 w-full max-w-6xl mx-auto px-5 py-8 lg:py-12">
      <div class="w-full grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
        
        <!-- COLUNA DIREITA NO DESKTOP / TOPO NO MOBILE: CARD DE LOGIN (5 cols) -->
        <div class="order-1 lg:order-2 lg:col-span-5 animate-fade-up-delay-1">
          <div class="bg-slate-900/85 backdrop-blur-xl border border-slate-800/90 hover:border-emerald-500/30 transition-colors duration-500 rounded-3xl p-6 sm:p-8 shadow-2xl shadow-black/50 relative overflow-hidden">
            <div class="absolute top-0 inset-x-0 h-1 bg-gradient-to-r from-emerald-500 via-teal-400 to-purple-500"></div>

            <div class="mb-6">
              <span class="text-[10px] font-black uppercase tracking-widest text-emerald-400">
                Acesso Seguro à Loja
              </span>
              <h2 class="text-xl font-black text-white mt-1">Bem-vindo de volta</h2>
              <p class="text-xs text-slate-400 mt-1">
                Entre com a sua conta de Dono ou Operador de Caixa.
              </p>
            </div>

            <form @submit.prevent="fazerLogin" class="space-y-4">
              <div>
                <label class="block text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-1.5">
                  Utilizador ou Email
                </label>
                <div class="relative">
                  <span class="absolute left-3.5 top-3 text-slate-500 text-sm">👤</span>
                  <input 
                    type="text" 
                    v-model="username"
                    placeholder="Ex: manuel ou email da loja"
                    autocomplete="username"
                    class="w-full bg-slate-950/90 border border-slate-800 rounded-xl pl-10 pr-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/40 transition-all"
                    required
                  />
                </div>
              </div>

              <div>
                <label class="block text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-1.5">
                  Palavra-passe
                </label>
                <div class="relative">
                  <span class="absolute left-3.5 top-3 text-slate-500 text-sm">🔑</span>
                  <input 
                    :type="mostrarSenha ? 'text' : 'password'" 
                    v-model="password"
                    placeholder="••••••••"
                    autocomplete="current-password"
                    class="w-full bg-slate-950/90 border border-slate-800 rounded-xl pl-10 pr-12 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/40 transition-all"
                    required
                  />
                  <button
                    type="button"
                    @click="mostrarSenha = !mostrarSenha"
                    class="absolute right-3 top-2.5 px-1.5 py-1 rounded-lg text-xs text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
                    :title="mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'"
                  >
                    {{ mostrarSenha ? '🙈' : '👁️' }}
                  </button>
                </div>
              </div>

              <div v-if="erro" class="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300 font-semibold flex items-start gap-2">
                <span class="shrink-0">⚠️</span>
                <span>{{ erro }}</span>
              </div>

              <button 
                type="submit"
                :disabled="loading"
                class="btn-shimmer w-full py-3.5 bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 disabled:opacity-50 text-slate-950 font-black rounded-xl text-sm transition-all flex items-center justify-center gap-2 shadow-xl shadow-emerald-500/20 active:scale-[0.98] cursor-pointer mt-2"
              >
                <span v-if="loading" class="animate-spin text-base">⏳</span>
                <span>{{ loading ? 'A Autenticar...' : 'Entrar no Sistema →' }}</span>
              </button>
            </form>

            <div class="mt-6 pt-5 border-t border-slate-800/80 text-center space-y-2">
              <p class="text-[11px] text-slate-400">
                Ainda não usa o KumbuControl na sua loja?
              </p>
              <button
                type="button"
                @click="isRegistarLojaOpen = true"
                class="w-full py-2.5 bg-emerald-500/15 hover:bg-emerald-500 border border-emerald-500/30 text-emerald-300 hover:text-slate-950 font-black rounded-xl text-xs transition-all flex items-center justify-center gap-2"
              >
                <span>🚀</span> Criar Minha Loja Agora (14 Dias Grátis)
              </button>
              <button
                type="button"
                @click="pedirTesteWhatsApp"
                class="w-full py-2 text-slate-400 hover:text-emerald-400 text-[11px] font-semibold transition-colors"
              >
                Ou falar primeiro no WhatsApp (+244 935 145 471) 💬
              </button>
            </div>
          </div>
        </div>

        <!-- COLUNA ESQUERDA NO DESKTOP: VITRINE DE VALOR (7 cols) -->
        <div class="order-2 lg:order-1 lg:col-span-7 space-y-6 animate-fade-up">
          <div class="space-y-3">
            <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 text-[11px] font-bold">
              <span>🇦🇴</span> Desenvolvido para Lojas, Boutiques e Comércio em Angola
            </div>
            <h1 class="text-3xl sm:text-4xl lg:text-[42px] font-black text-white leading-[1.12] tracking-tight">
              Controle o seu caixa, impeça desvios e venda também no
              <span class="bg-gradient-to-r from-emerald-400 via-teal-300 to-pink-400 bg-clip-text text-transparent">
                Instagram & WhatsApp.
              </span>
            </h1>
            <p class="text-sm text-slate-400 max-w-xl leading-relaxed">
              Tudo num único painel simples e rápido: Ponto de Venda em Kwanzas, Fecho Cego com alerta no WhatsApp do dono, stock em tempo real e Catálogo Online com fotos e vídeos.
            </p>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div
              v-for="item in destaques"
              :key="item.titulo"
              class="bg-slate-900/60 backdrop-blur-md border border-slate-800/80 hover:border-emerald-500/40 hover:-translate-y-1 rounded-2xl p-4 transition-all duration-300 group shadow-lg shadow-black/20"
            >
              <div class="flex items-start gap-3">
                <div class="w-10 h-10 rounded-xl bg-slate-950 border border-slate-800 group-hover:border-emerald-500/40 group-hover:scale-110 transition-all flex items-center justify-center text-lg shrink-0">
                  {{ item.icone }}
                </div>
                <div>
                  <h3 class="text-xs font-black text-white group-hover:text-emerald-300 transition-colors">
                    {{ item.titulo }}
                  </h3>
                  <p class="text-[11px] text-slate-400 mt-1 leading-relaxed">
                    {{ item.desc }}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-x-5 gap-y-2 pt-1 text-[11px] font-semibold text-slate-400">
            <span class="flex items-center gap-1.5"><span class="text-emerald-400">✓</span> Kwanzas (Kz) & Multicaixa Express</span>
            <span class="flex items-center gap-1.5"><span class="text-emerald-400">✓</span> Impressoras Térmicas 58/80mm</span>
            <span class="flex items-center gap-1.5"><span class="text-emerald-400">✓</span> Instalável no Telemóvel e PC</span>
          </div>
        </div>

      </div>
    </section>

    <!-- SECÇÃO 2: VITRINE PÚBLICA DE LOJAS & PRODUTOS (MINI-MARKETPLACE ANGOLA) -->
    <section id="vitrine-lojas" class="relative z-10 w-full max-w-6xl mx-auto px-5 py-10 border-t border-slate-900/90 animate-fade-up-delay-2">
      <div class="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-6">
        <div class="space-y-1.5">
          <span class="inline-flex items-center gap-1.5 text-[10px] font-black uppercase tracking-widest px-2.5 py-1 rounded-full bg-teal-500/10 text-teal-300 border border-teal-500/25">
            <span class="w-1.5 h-1.5 rounded-full bg-teal-400 animate-ping"></span>
            Montra Ao Vivo • Stock em Tempo Real
          </span>
          <h2 class="text-2xl sm:text-3xl font-black text-white">
            🛍️ Lojas & Produtos em Destaque
          </h2>
          <p class="text-xs text-slate-400 max-w-xl">
            Explore artigos reais das lojas parceiras do KumbuControl em Angola, veja fotos e vídeos e peça diretamente pelo WhatsApp da loja.
          </p>
        </div>

        <!-- Pesquisa na Vitrine -->
        <div class="relative w-full md:w-72">
          <span class="absolute left-3.5 top-2.5 text-slate-500 text-xs">🔍</span>
          <input
            v-model="buscaVitrine"
            type="text"
            placeholder="Procurar produto ou loja..."
            class="w-full bg-slate-900/90 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-teal-500"
          />
        </div>
      </div>

      <!-- Chips das Lojas Parceiras -->
      <div v-if="lojasPublicas.length > 0" class="flex items-center gap-2 overflow-x-auto pb-3 mb-5">
        <button
          type="button"
          @click="lojaSelecionadaId = 'TODAS'"
          class="px-3.5 py-2 rounded-xl text-xs font-bold shrink-0 transition-all border"
          :class="lojaSelecionadaId === 'TODAS' ? 'bg-emerald-500 text-slate-950 border-emerald-400 font-black shadow-md' : 'bg-slate-900/80 border-slate-800 text-slate-300 hover:text-white'"
        >
          ✨ Todas as Lojas ({{ lojasPublicas.length }})
        </button>

        <div
          v-for="loja in lojasPublicas"
          :key="loja.id"
          class="inline-flex items-center rounded-xl border shrink-0 overflow-hidden transition-all"
          :class="lojaSelecionadaId === loja.id ? 'bg-teal-500/20 border-teal-400 text-teal-200' : 'bg-slate-900/80 border-slate-800 text-slate-300'"
        >
          <button
            type="button"
            @click="lojaSelecionadaId = loja.id"
            class="px-3 py-2 text-xs font-bold hover:text-white flex items-center gap-1.5"
          >
            <span>🏪</span> {{ loja.nome }}
            <span class="text-[10px] opacity-70">({{ loja.total_produtos }})</span>
          </button>
          <a
            :href="`/loja/${loja.slug}`"
            target="_blank"
            class="px-2.5 py-2 border-l border-slate-800 hover:bg-emerald-500 hover:text-slate-950 text-[10px] font-black transition-colors"
            :title="`Abrir catálogo completo de ${loja.nome}`"
          >
            Abrir ↗
          </a>
        </div>
      </div>

      <!-- Loading Vitrine -->
      <div v-if="loadingVitrine" class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
        <div v-for="n in 4" :key="n" class="bg-slate-900/60 border border-slate-800 rounded-2xl p-3 animate-pulse space-y-3">
          <div class="aspect-square rounded-xl bg-slate-800/70"></div>
          <div class="h-3 bg-slate-800 rounded w-3/4"></div>
          <div class="h-4 bg-slate-800 rounded w-1/2"></div>
        </div>
      </div>

      <!-- Sem Produtos Anunciados na Vitrine -->
      <div v-else-if="produtosPublicos.length === 0" class="bg-slate-900/60 border border-slate-800 rounded-3xl p-8 text-center space-y-3">
        <div class="text-3xl">🌟</div>
        <h3 class="text-sm font-black text-white">Espaço Reservado para Produtos em Destaque das Lojas</h3>
        <p class="text-xs text-slate-400 max-w-md mx-auto leading-relaxed">
          Cada loja decide livremente quais artigos quer anunciar aqui (desligado por defeito para total privacidade). Crie a sua loja grátis e ative <strong>"🌟 Anunciar na Vitrine Principal"</strong> nos seus melhores produtos!
        </p>
        <button
          type="button"
          @click="isRegistarLojaOpen = true"
          class="px-5 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-xs transition-all active:scale-95"
        >
          🚀 Anunciar a Minha Loja (14 Dias Grátis)
        </button>
      </div>

      <!-- Pesquisa sem correspondência -->
      <div v-else-if="produtosVitrineFiltrados.length === 0" class="bg-slate-900/50 border border-slate-800 rounded-2xl py-12 text-center text-xs text-slate-400">
        Nenhum produto encontrado com esta pesquisa. Experimente selecionar "Todas as Lojas".
      </div>

      <!-- Grelha de Produtos das Lojas -->
      <div v-else class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
        <div
          v-for="prod in produtosVitrineFiltrados"
          :key="prod.id"
          class="group bg-slate-900/80 backdrop-blur-md border border-slate-800 hover:border-emerald-500/40 hover:-translate-y-1 rounded-2xl overflow-hidden flex flex-col shadow-xl transition-all duration-300"
        >
          <!-- Capa: Foto ou Vídeo -->
          <div class="aspect-square bg-slate-950 relative overflow-hidden flex items-center justify-center">
            <img
              v-if="prod.imagem_url"
              :src="prod.imagem_url"
              :alt="prod.nome"
              class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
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
            <div v-else class="text-4xl text-slate-700 group-hover:scale-110 transition-transform">
              {{ prod.video_url ? '🎬' : '🛍️' }}
            </div>

            <!-- Badge Loja -->
            <a
              :href="`/loja/${prod.loja_slug}`"
              target="_blank"
              class="absolute top-2 left-2 max-w-[85%] truncate px-2 py-0.5 rounded-full bg-slate-950/85 backdrop-blur-md border border-slate-700/80 text-[9px] font-black text-teal-300 hover:text-white"
            >
              🏪 {{ prod.loja_nome }}
            </a>

            <!-- Badge Promoção -->
            <span
              v-if="percentualDesconto(prod) > 0"
              class="absolute top-2 right-2 px-2 py-0.5 rounded-full bg-rose-600 text-white text-[9px] font-black shadow-lg"
            >
              -{{ percentualDesconto(prod) }}%
            </span>

            <!-- Botão Play Vídeo -->
            <button
              v-if="prod.video_url"
              type="button"
              @click="produtoVideoAberto = prod"
              class="absolute bottom-2 right-2 px-2.5 py-1 rounded-full bg-gradient-to-r from-pink-600 to-purple-600 hover:scale-105 text-white text-[10px] font-black shadow-lg flex items-center gap-1 transition-all"
            >
              <span>▶</span> Vídeo
            </button>
          </div>

          <!-- Detalhes -->
          <div class="p-3.5 flex-1 flex flex-col justify-between gap-2.5">
            <div>
              <span class="text-[10px] text-slate-500 font-semibold">{{ prod.categoria_nome }} • {{ prod.stock_atual }} un</span>
              <h3 class="text-xs font-bold text-white group-hover:text-emerald-300 transition-colors line-clamp-2 mt-0.5 leading-snug">
                {{ prod.nome }}
              </h3>
            </div>

            <div class="space-y-2">
              <div class="flex items-baseline gap-1.5 flex-wrap">
                <span class="text-sm font-black text-emerald-400">
                  {{ formatKz(precoEfetivo(prod)) }}
                </span>
                <span v-if="percentualDesconto(prod) > 0" class="text-[10px] text-slate-500 line-through">
                  {{ formatKz(prod.preco_venda) }}
                </span>
              </div>
              <div class="flex items-center gap-1.5">
                <button
                  type="button"
                  @click="pedirProdutoWhatsApp(prod)"
                  class="flex-1 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-[10px] transition-all active:scale-95"
                >
                  💬 Pedir
                </button>
                <a
                  :href="`/loja/${prod.loja_slug}`"
                  target="_blank"
                  class="px-2.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold rounded-xl text-[10px] transition-all"
                  title="Ver catálogo completo desta loja"
                >
                  Loja ↗
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Rodapé Discreto -->
    <footer class="relative z-10 w-full max-w-6xl mx-auto px-5 py-5 border-t border-slate-900 flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-slate-500">
      <span>© 2026 <strong class="text-slate-300">KumbuControl Angola</strong> — Todos os direitos reservados.</span>
      <span>Acesso seguro encriptado • Multi-loja • WhatsApp +244 935 145 471</span>
    </footer>

    <!-- Modal Player de Vídeo na Página Inicial -->
    <div v-if="produtoVideoAberto && videoInfoAtual" class="fixed inset-0 z-50 bg-slate-950/92 backdrop-blur-md flex items-center justify-center p-4">
      <div class="bg-slate-900 border border-pink-500/30 w-full max-w-md rounded-3xl overflow-hidden shadow-2xl flex flex-col max-h-[92vh]">
        <div class="flex items-center justify-between px-4 py-3 border-b border-slate-800">
          <div class="min-w-0 pr-2">
            <div class="text-xs font-black text-white truncate">🎬 {{ produtoVideoAberto.nome }}</div>
            <div class="text-[11px] text-emerald-400 font-black">
              {{ formatKz(produtoVideoAberto.preco_venda) }} • <span class="text-teal-300">{{ produtoVideoAberto.loja_nome }}</span>
            </div>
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
            <a :href="videoInfoAtual.original" target="_blank" class="inline-block px-5 py-2.5 bg-pink-600 text-white font-black rounded-xl text-xs">
              Abrir Vídeo ↗
            </a>
          </div>
        </div>

        <div class="p-4 border-t border-slate-800 flex items-center gap-2">
          <button
            @click="pedirProdutoWhatsApp(produtoVideoAberto)"
            class="flex-1 py-3 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-xs shadow-lg active:scale-95 transition-all"
          >
            💬 Pedir no WhatsApp ({{ formatKz(produtoVideoAberto.preco_venda) }})
          </button>
          <a
            :href="`/loja/${produtoVideoAberto.loja_slug}`"
            target="_blank"
            class="px-3.5 py-3 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold rounded-xl text-xs shrink-0"
          >
            Ver Loja ↗
          </a>
        </div>
      </div>
    </div>

    <!-- Modal Auto-Registo de Nova Loja (14 Dias Grátis) -->
    <RegistarLojaModal
      :isOpen="isRegistarLojaOpen"
      @close="isRegistarLojaOpen = false"
      @registo-sucesso="u => emit('login-sucesso', u)"
    />

  </div>
</template>
