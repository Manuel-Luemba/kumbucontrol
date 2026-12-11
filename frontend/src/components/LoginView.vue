<script setup>
import { ref } from 'vue'
import axios from 'axios'

const emit = defineEmits(['login-sucesso', 'conta-bloqueada'])

const username = ref('')
const password = ref('')
const mostrarSenha = ref(false)
const erro = ref('')
const loading = ref(false)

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

const pedirTesteWhatsApp = () => {
  const msg = 'Olá Equipa KumbuControl! Vi o sistema e gostaria de pedir um teste gratuito para a minha loja.'
  window.open(`https://wa.me/244923123456?text=${encodeURIComponent(msg)}`, '_blank')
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
</script>

<template>
  <div class="min-h-screen bg-slate-950 text-slate-100 relative overflow-hidden flex flex-col justify-between">
    
    <!-- Fundo Decorativo (Glows Esmeralda & Roxo + Grelha Subtil) -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden">
      <div class="absolute -top-32 -left-32 w-[420px] h-[420px] rounded-full bg-emerald-500/10 blur-[120px]"></div>
      <div class="absolute top-1/2 -right-32 w-[380px] h-[380px] rounded-full bg-teal-500/10 blur-[120px]"></div>
      <div class="absolute -bottom-32 left-1/3 w-[360px] h-[360px] rounded-full bg-purple-600/10 blur-[120px]"></div>
      <div
        class="absolute inset-0 opacity-[0.04]"
        style="background-image: linear-gradient(to right, #94a3b8 1px, transparent 1px), linear-gradient(to bottom, #94a3b8 1px, transparent 1px); background-size: 40px 40px;"
      ></div>
    </div>

    <!-- Barra Superior Minimalista -->
    <header class="relative z-10 w-full max-w-6xl mx-auto px-5 pt-6 pb-2 flex items-center justify-between">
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
        <span class="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-900/80 border border-slate-800 text-[11px] font-semibold text-slate-300">
          <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          Sistema Online • v3.0
        </span>
        <button
          type="button"
          @click="pedirTesteWhatsApp"
          class="px-3.5 py-1.5 rounded-xl bg-emerald-500/10 hover:bg-emerald-500 text-emerald-400 hover:text-slate-950 border border-emerald-500/30 text-xs font-bold transition-all active:scale-95"
        >
          💬 Pedir Teste Grátis
        </button>
      </div>
    </header>

    <!-- Conteúdo Central (Split-Screen: No Mobile Login aparece primeiro; no Desktop Vitrine à esquerda + Login à direita) -->
    <main class="relative z-10 w-full max-w-6xl mx-auto px-5 py-8 lg:py-10 flex-1 flex items-center">
      <div class="w-full grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
        
        <!-- COLUNA DIREITA NO DESKTOP / TOPO NO MOBILE: CARD DE LOGIN (5 cols) -->
        <div class="order-1 lg:order-2 lg:col-span-5">
          <div class="bg-slate-900/85 backdrop-blur-xl border border-slate-800/90 rounded-3xl p-6 sm:p-8 shadow-2xl shadow-black/50 relative overflow-hidden">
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

              <!-- Mensagem de Erro -->
              <div v-if="erro" class="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300 font-semibold flex items-start gap-2">
                <span class="shrink-0">⚠️</span>
                <span>{{ erro }}</span>
              </div>

              <!-- Botão Entrar -->
              <button 
                type="submit"
                :disabled="loading"
                class="w-full py-3.5 bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 disabled:opacity-50 text-slate-950 font-black rounded-xl text-sm transition-all flex items-center justify-center gap-2 shadow-xl shadow-emerald-500/20 active:scale-[0.98] cursor-pointer mt-2"
              >
                <span v-if="loading" class="animate-spin text-base">⏳</span>
                <span>{{ loading ? 'A Autenticar...' : 'Entrar no Sistema →' }}</span>
              </button>
            </form>

            <!-- CTA Captação para Novos Clientes -->
            <div class="mt-6 pt-5 border-t border-slate-800/80 text-center space-y-2.5">
              <p class="text-[11px] text-slate-400">
                Ainda não usa o KumbuControl na sua loja?
              </p>
              <button
                type="button"
                @click="pedirTesteWhatsApp"
                class="w-full py-2.5 bg-slate-950 hover:bg-slate-800 border border-slate-800 hover:border-emerald-500/30 text-slate-200 font-bold rounded-xl text-xs transition-all flex items-center justify-center gap-2"
              >
                <span>💬</span> Cadastrar Minha Loja (Teste Grátis)
              </button>
            </div>
          </div>
        </div>

        <!-- COLUNA ESQUERDA NO DESKTOP / ABAIXO NO MOBILE: VITRINE DE VALOR (7 cols) -->
        <div class="order-2 lg:order-1 lg:col-span-7 space-y-6">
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

          <!-- Grid de 4 Diferenciais -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div
              v-for="item in destaques"
              :key="item.titulo"
              class="bg-slate-900/60 backdrop-blur-md border border-slate-800/80 hover:border-emerald-500/30 rounded-2xl p-4 transition-all group"
            >
              <div class="flex items-start gap-3">
                <div class="w-10 h-10 rounded-xl bg-slate-950 border border-slate-800 group-hover:border-emerald-500/30 flex items-center justify-center text-lg shrink-0">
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

          <!-- Barra de Garantias / Compatibilidade -->
          <div class="flex flex-wrap items-center gap-x-5 gap-y-2 pt-1 text-[11px] font-semibold text-slate-400">
            <span class="flex items-center gap-1.5"><span class="text-emerald-400">✓</span> Kwanzas (Kz) & Multicaixa Express</span>
            <span class="flex items-center gap-1.5"><span class="text-emerald-400">✓</span> Impressoras Térmicas 58/80mm</span>
            <span class="flex items-center gap-1.5"><span class="text-emerald-400">✓</span> Instalável no Telemóvel e PC</span>
          </div>
        </div>

      </div>
    </main>

    <!-- Rodapé Discreto -->
    <footer class="relative z-10 w-full max-w-6xl mx-auto px-5 py-4 border-t border-slate-900 flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-slate-500">
      <span>© 2026 <strong class="text-slate-300">KumbuControl Angola</strong> — Todos os direitos reservados.</span>
      <span>Acesso seguro encriptado • Multi-loja</span>
    </footer>

  </div>
</template>
