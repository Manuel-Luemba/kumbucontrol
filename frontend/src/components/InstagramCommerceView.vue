<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const props = defineProps({
  empresaNome: String,
  telefoneDono: String
})

const loading = ref(false)
const salvando = ref(false)
const simulando = ref(false)
const mensagemSucesso = ref('')
const mensagemErro = ref('')

// Configurações da Meta / Instagram
const config = ref({
  instagram_ativo: false,
  instagram_username: '',
  instagram_page_id: '',
  instagram_access_token: '',
  instagram_webhook_verify_token: 'kumbu_insta_verify_2026',
  instagram_saudacao: 'Olá! Bem-vindo(a) à nossa loja. Sou o assistente automático KumbuControl. Como posso ajudar?',
  instagram_instrucoes_pagamento: 'Para reservar o seu artigo, envie o valor por Multicaixa Express e anexe o comprovativo aqui.',
  webhook_url: 'https://kumbucontrol-api.onrender.com/api/webhooks/instagram',
  total_produtos_conectados: 0
})

const mostrarToken = ref(false)

// Histórico do Simulador de Conversa
const perguntaSimulada = ref('')
const historicoChat = ref([
  {
    tipo: 'bot',
    texto: '✨ Olá! Sou o assistente automático da loja. Digite o que procura para ver preços e disponibilidade em tempo real no nosso balcão!'
  }
])

const carregarConfig = async () => {
  try {
    loading.value = true
    const res = await axios.get('/api/instagram/config')
    if (res.data) {
      config.value = { ...config.value, ...res.data }
    }
  } catch (err) {
    console.error('Erro ao carregar configurações do Instagram:', err)
  } finally {
    loading.value = false
  }
}

const salvarConfiguracoes = async () => {
  try {
    salvando.value = true
    mensagemSucesso.value = ''
    mensagemErro.value = ''
    const res = await axios.post('/api/instagram/config', config.value)
    mensagemSucesso.value = res.data?.mensagem || 'Configurações do Instagram salvas com sucesso!'
    setTimeout(() => {
      mensagemSucesso.value = ''
    }, 4000)
  } catch (err) {
    mensagemErro.value = err.response?.data?.erro || 'Erro ao salvar configurações do Instagram.'
  } finally {
    salvando.value = false
  }
}

const copiarTexto = (txt, label) => {
  if (navigator.clipboard) {
    navigator.clipboard.writeText(txt)
    alert(`${label} copiado para a área de transferência!`)
  } else {
    prompt(`Copie o ${label}:`, txt)
  }
}

const enviarPerguntaSimulada = async (textoPersonalizado = null) => {
  const txt = textoPersonalizado || perguntaSimulada.value
  if (!txt || !txt.trim()) return

  // Adicionar mensagem do cliente ao chat
  historicoChat.value.push({
    tipo: 'cliente',
    texto: txt.trim()
  })

  const msgEnviar = txt.trim()
  perguntaSimulada.value = ''

  try {
    simulando.value = true
    const res = await axios.post('/api/instagram/simular', {
      mensagem: msgEnviar
    })
    
    // Adicionar resposta do bot
    historicoChat.value.push({
      tipo: 'bot',
      texto: res.data?.resposta_bot || 'Não foi possível gerar resposta.'
    })
  } catch (err) {
    historicoChat.value.push({
      tipo: 'bot',
      texto: '⚠️ Erro ao consultar catálogo no balcão. Verifique a sua ligação à internet.'
    })
  } finally {
    simulando.value = false
  }
}

onMounted(() => {
  carregarConfig()
})
</script>

<template>
  <div class="space-y-6">
    
    <!-- Banner de Apresentação Social Commerce -->
    <div class="relative overflow-hidden rounded-3xl bg-gradient-to-r from-purple-900/40 via-pink-900/30 to-amber-900/20 border border-pink-500/30 p-6 shadow-xl">
      <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div class="space-y-1.5 max-w-2xl">
          <div class="flex items-center gap-2.5">
            <span class="w-8 h-8 rounded-xl bg-gradient-to-tr from-amber-500 via-rose-500 to-purple-600 flex items-center justify-center text-white text-base font-bold shadow-md">
              📸
            </span>
            <h2 class="text-lg font-black text-white">Instagram Direct & Catálogo de Vendas Online</h2>
            <span class="text-[10px] font-black uppercase px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              Zero Taxas da Meta
            </span>
          </div>
          <p class="text-xs text-slate-300 leading-relaxed">
            Responde instantaneamente às clientes que perguntam <em>"Preço pf"</em> ou <em>"Ainda tem em stock?"</em> no Direct. O sistema pesquisa os teus produtos cadastrados no KumbuControl e informa o preço oficial em Kwanzas e a disponibilidade do balcão na hora.
          </p>
        </div>

        <!-- Switch Principal: Ativo / Inativo -->
        <div class="bg-slate-950/80 backdrop-blur-md px-4 py-3 rounded-2xl border border-slate-800 flex items-center gap-3">
          <div>
            <div class="text-xs font-black text-white">
              {{ config.instagram_ativo ? '🟢 Atendimento Ativo' : '⚪ Atendimento Desligado' }}
            </div>
            <div class="text-[10px] text-slate-400">
              {{ config.instagram_ativo ? 'Respostas automáticas no Direct ligadas' : 'Pausado temporariamente' }}
            </div>
          </div>
          <button 
            type="button"
            @click="config.instagram_ativo = !config.instagram_ativo"
            class="w-12 h-6 flex items-center rounded-full p-1 transition-colors duration-300 focus:outline-none"
            :class="config.instagram_ativo ? 'bg-gradient-to-r from-pink-500 to-purple-600' : 'bg-slate-800'"
          >
            <div 
              class="bg-white w-4 h-4 rounded-full shadow-md transform transition-transform duration-300"
              :class="config.instagram_ativo ? 'translate-x-6' : 'translate-x-0'"
            ></div>
          </button>
        </div>
      </div>

      <!-- Métricas do Catálogo Sincronizado -->
      <div class="mt-4 pt-4 border-t border-slate-800/80 flex flex-wrap items-center gap-6 text-xs text-slate-400">
        <div>
          📦 Produtos Prontos no Balcão: <strong class="text-emerald-400 font-bold">{{ config.total_produtos_conectados }} artigos</strong>
        </div>
        <div>
          💳 Pagamento Padrão: <strong class="text-purple-400 font-bold">Multicaixa Express</strong>
        </div>
        <div>
          ⚡ Tempo Médio de Resposta: <strong class="text-amber-400 font-bold">&lt; 2 segundos</strong>
        </div>
      </div>
    </div>

    <!-- Feedback de Sucesso ou Erro -->
    <div v-if="mensagemSucesso" class="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs font-bold flex items-center gap-2">
      <span>✓</span> {{ mensagemSucesso }}
    </div>
    <div v-if="mensagemErro" class="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-400 text-xs font-bold flex items-center gap-2">
      <span>✕</span> {{ mensagemErro }}
    </div>

    <!-- Grade: 2 Colunas (Configurações vs Simulador Interativo) -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">

      <!-- COLUNA ESQUERDA: Formulário de Configuração (7 cols) -->
      <div class="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-5">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <h3 class="text-sm font-black text-white flex items-center gap-2">
            <span>⚙️</span> Definições da Loja no Instagram
          </h3>
          <span class="text-[11px] text-slate-500 font-medium">Meta Graph API v19.0</span>
        </div>

        <div class="space-y-4 text-xs">
          <!-- Nome da Conta do Instagram -->
          <div>
            <label class="block font-bold text-slate-300 mb-1">
              Nome de Utilizador do Instagram (@da_loja)
            </label>
            <div class="relative">
              <span class="absolute left-3.5 top-2.5 text-slate-500 font-bold">@</span>
              <input 
                type="text" 
                v-model="config.instagram_username"
                placeholder="ex: jacishop_bijuterias"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl pl-8 pr-4 py-2.5 text-white placeholder-slate-600 focus:outline-none focus:border-pink-500 font-medium"
              />
            </div>
            <p class="text-[10px] text-slate-500 mt-1">
              O endereço público do Instagram que os clientes usam para encontrar a tua loja.
            </p>
          </div>

          <!-- Mensagem de Saudação -->
          <div>
            <label class="block font-bold text-slate-300 mb-1">
              Mensagem de Boas-Vindas no Direct
            </label>
            <textarea 
              v-model="config.instagram_saudacao"
              rows="2"
              placeholder="Ex: Olá! Bem-vinda à nossa loja. Como podemos ajudar hoje?"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-white placeholder-slate-600 focus:outline-none focus:border-pink-500 text-xs resize-none"
            ></textarea>
            <p class="text-[10px] text-slate-500 mt-0.5">
              Enviada quando a cliente diz "olá", "boa tarde" ou envia a primeira mensagem.
            </p>
          </div>

          <!-- Instruções de Pagamento Multicaixa Express -->
          <div>
            <label class="block font-bold text-slate-300 mb-1">
              Instruções de Pagamento & Reserva (Express / IBAN)
            </label>
            <textarea 
              v-model="config.instagram_instrucoes_pagamento"
              rows="3"
              placeholder="Ex: Para reservar, envie pagamento por Multicaixa Express para o número 921 642 482 e anexe o talão aqui."
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-white placeholder-slate-600 focus:outline-none focus:border-pink-500 text-xs resize-none font-mono"
            ></textarea>
            <p class="text-[10px] text-slate-500 mt-0.5">
              Adicionada automaticamente no final de todas as consultas de preços e reservas.
            </p>
          </div>

          <!-- Dados Técnicos do Webhook da Meta -->
          <div class="pt-2 border-t border-slate-800/80 space-y-3">
            <h4 class="text-[11px] font-black uppercase text-purple-400 tracking-wider">
              🔗 Conexão Oficial com o Facebook Developers (Meta)
            </h4>

            <div>
              <label class="block font-bold text-slate-400 mb-1">URL de Retorno (Webhook URL)</label>
              <div class="flex gap-2">
                <input 
                  type="text" 
                  readonly 
                  :value="config.webhook_url"
                  class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-[11px] text-slate-400 font-mono select-all focus:outline-none"
                />
                <button 
                  type="button"
                  @click="copiarTexto(config.webhook_url, 'Webhook URL')"
                  class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold rounded-xl text-xs transition-all active:scale-95"
                >
                  📋 Copiar
                </button>
              </div>
            </div>

            <div>
              <label class="block font-bold text-slate-400 mb-1">Token de Verificação (Verify Token)</label>
              <div class="flex gap-2">
                <input 
                  type="text" 
                  v-model="config.instagram_webhook_verify_token"
                  class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-[11px] text-slate-300 font-mono focus:outline-none focus:border-purple-500"
                />
                <button 
                  type="button"
                  @click="copiarTexto(config.instagram_webhook_verify_token, 'Verify Token')"
                  class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold rounded-xl text-xs transition-all active:scale-95"
                >
                  📋 Copiar
                </button>
              </div>
            </div>

            <div>
              <div class="flex items-center justify-between mb-1">
                <label class="font-bold text-slate-400">Token de Acesso da Meta (Page Access Token)</label>
                <button 
                  type="button"
                  @click="mostrarToken = !mostrarToken"
                  class="text-[10px] text-purple-400 hover:underline font-bold"
                >
                  {{ mostrarToken ? 'Ocultar' : 'Mostrar' }}
                </button>
              </div>
              <input 
                :type="mostrarToken ? 'text' : 'password'"
                v-model="config.instagram_access_token"
                placeholder="EAAB... (Cole aqui o token gerado no Meta for Developers)"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-[11px] text-white font-mono placeholder-slate-600 focus:outline-none focus:border-purple-500"
              />
              <p class="text-[10px] text-slate-500 mt-1">
                Permite ao KumbuControl disparar as mensagens de volta diretamente na caixa de entrada do Instagram da cliente.
              </p>
            </div>
          </div>

          <!-- Botão Guardar Configurações -->
          <div class="pt-3">
            <button 
              type="button"
              @click="salvarConfiguracoes"
              :disabled="salvando"
              class="w-full py-3 bg-gradient-to-r from-purple-600 via-pink-600 to-amber-600 hover:opacity-95 text-white font-black rounded-xl text-xs transition-all shadow-lg shadow-pink-600/20 active:scale-95 flex items-center justify-center gap-2"
            >
              <span>💾</span> {{ salvando ? 'A Gravar...' : 'Guardar Configurações do Instagram' }}
            </button>
          </div>

        </div>
      </div>

      <!-- COLUNA DIREITA: Simulador Interativo do Direct (5 cols) -->
      <div class="lg:col-span-5 flex flex-col h-full bg-slate-950 border border-slate-800 rounded-3xl p-5 shadow-2xl">
        
        <!-- Topo da Janela do Direct -->
        <div class="flex items-center justify-between pb-3 border-b border-slate-800/80">
          <div class="flex items-center gap-2.5">
            <div class="w-9 h-9 rounded-full bg-gradient-to-tr from-amber-500 via-rose-500 to-purple-600 p-[2px]">
              <div class="w-full h-full bg-slate-900 rounded-full flex items-center justify-center text-xs font-black text-white">
                🛍️
              </div>
            </div>
            <div>
              <div class="text-xs font-black text-white flex items-center gap-1.5">
                <span>{{ config.instagram_username ? '@' + config.instagram_username : (empresaNome || 'Minha Loja') }}</span>
                <span class="w-2 h-2 rounded-full bg-emerald-400" title="Online"></span>
              </div>
              <div class="text-[10px] text-slate-500">KumbuControl Direct Bot</div>
            </div>
          </div>
          <button 
            type="button"
            @click="historicoChat = [{ tipo: 'bot', texto: '✨ Conversa reiniciada. Teste outra pergunta!' }]"
            class="text-[11px] text-slate-400 hover:text-white px-2 py-1 rounded bg-slate-900 border border-slate-800 font-bold"
            title="Limpar histórico do simulador"
          >
            Limpar
          </button>
        </div>

        <!-- Área de Mensagens (Chat Scroll) -->
        <div class="flex-1 overflow-y-auto py-4 space-y-3 max-h-[460px] min-h-[360px] pr-1">
          <div 
            v-for="(msg, i) in historicoChat" 
            :key="i"
            class="flex flex-col"
            :class="msg.tipo === 'cliente' ? 'items-end' : 'items-start'"
          >
            <div 
              class="max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs whitespace-pre-wrap leading-relaxed shadow-md"
              :class="msg.tipo === 'cliente' 
                ? 'bg-purple-600 text-white rounded-br-xs' 
                : 'bg-slate-900 text-slate-200 border border-slate-800 rounded-bl-xs font-sans'"
            >
              {{ msg.texto }}
            </div>
            <span class="text-[9px] text-slate-600 px-1 mt-0.5">
              {{ msg.tipo === 'cliente' ? 'Cliente no Instagram' : 'Robô KumbuControl' }}
            </span>
          </div>

          <div v-if="simulando" class="flex items-center gap-1 text-[11px] text-slate-500 italic p-2">
            <span class="animate-bounce">●</span>
            <span class="animate-bounce delay-100">●</span>
            <span class="animate-bounce delay-200">●</span>
            <span class="ml-1">A consultar o stock no balcão da loja...</span>
          </div>
        </div>

        <!-- Sugestões Rápidas de Teste (Chips) -->
        <div class="pt-2 border-t border-slate-800/80">
          <div class="text-[10px] font-bold text-slate-500 mb-1.5">Perguntas Rápidas para Testar:</div>
          <div class="flex flex-wrap gap-1 mb-3">
            <button 
              type="button"
              @click="enviarPerguntaSimulada('quanto custa?')"
              class="px-2 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-lg text-[10px] font-semibold text-slate-300 active:scale-95 transition-all"
            >
              Quanto custa?
            </button>
            <button 
              type="button"
              @click="enviarPerguntaSimulada('tem anel dourado?')"
              class="px-2 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-lg text-[10px] font-semibold text-slate-300 active:scale-95 transition-all"
            >
              Tem anel?
            </button>
            <button 
              type="button"
              @click="enviarPerguntaSimulada('qual o vosso express?')"
              class="px-2 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-lg text-[10px] font-semibold text-slate-300 active:scale-95 transition-all"
            >
              Como pagar por Express?
            </button>
          </div>

          <!-- Input de Envio de Pergunta -->
          <form @submit.prevent="enviarPerguntaSimulada()" class="flex gap-2">
            <input 
              type="text" 
              v-model="perguntaSimulada"
              placeholder="Digite como se fosses uma cliente..."
              class="flex-1 bg-slate-900 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-pink-500"
            />
            <button 
              type="submit"
              :disabled="simulando || !perguntaSimulada.trim()"
              class="px-4 py-2.5 bg-gradient-to-r from-pink-600 to-purple-600 hover:opacity-90 disabled:opacity-40 text-white font-bold rounded-xl text-xs transition-all shadow-md active:scale-95"
            >
              Enviar
            </button>
          </form>
        </div>

      </div>

    </div>

  </div>
</template>
