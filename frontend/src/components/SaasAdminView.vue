<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'
import { toast } from '../utils/toast'
import GerirContaSaasModal from './GerirContaSaasModal.vue'

const props = defineProps({
  empresas: {
    type: Array,
    default: () => []
  },
  loading: Boolean
})

const emit = defineEmits([
  'atualizar',
  'abrir-modal-nova-empresa',
  'toggle-status-empresa',
  'estender-teste',
  'entrar-como-loja'
])

const busca = ref('')
const filtroStatus = ref('TODAS') // 'TODAS', 'ATIVAS', 'BLOQUEADAS'

// Modal Completo de Gerir Conta (Editar, Reset Senha, Utilizadores, Eliminar)
const empresaParaGerir = ref(null)

// Modal Alterar Própria Senha (SuperAdmin)
const isModalMinhaSenhaOpen = ref(false)
const senhaAtualInput = ref('')
const novaMinhaSenhaInput = ref('')
const loadingMinhaSenha = ref(false)

const alterarMinhaSenha = async () => {
  if (!senhaAtualInput.value || !novaMinhaSenhaInput.value || novaMinhaSenhaInput.value.trim().length < 4) {
    toast.warning('Informe a senha atual e uma nova senha com pelo menos 4 caracteres.')
    return
  }
  try {
    loadingMinhaSenha.value = true
    const res = await axios.post('/api/auth/alterar-minha-senha', {
      senha_atual: senhaAtualInput.value,
      nova_senha: novaMinhaSenhaInput.value.trim()
    })
    toast.success(res.data?.mensagem || 'Palavra-passe atualizada!')
    isModalMinhaSenhaOpen.value = false
    senhaAtualInput.value = ''
    novaMinhaSenhaInput.value = ''
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao alterar palavra-passe.')
  } finally {
    loadingMinhaSenha.value = false
  }
}

const cobrarRenovacaoWhatsApp = (emp) => {
  const tel = (emp.telefone_dono || '').replace(/\D/g, '')
  if (!tel) {
    toast.warning('Esta loja não tem WhatsApp registado.')
    return
  }
  const telFinal = tel.startsWith('244') ? tel : `244${tel}`
  const msg = `Olá *${emp.dono_nome || emp.nome}*! 👋\nDa equipa *KumbuControl* — passamos para lembrar que a assinatura da loja *${emp.nome}* está próxima da renovação (mensalidade: *${formatKz(emp.valor_mensalidade || 15000)}*).\n\nEnvie o comprovativo por Multicaixa Express para mantermos o seu caixa e catálogo 100% ativos sem interrupções! 🚀`
  window.open(`https://wa.me/${telFinal}?text=${encodeURIComponent(msg)}`, '_blank')
}

const lojasAVencer = computed(() => props.empresas.filter(e => e.vence_em_breve).length)

// Modal Elegante de Prazo de Teste (Substitui prompt() nativo)
const empresaParaTeste = ref(null)
const diasTesteInput = ref(30)

// Modal de Renovação / Pagamento de Mensalidade
const empresaParaRenovar = ref(null)
const valorMensalidadeInput = ref(15000)
const diasRenovacaoInput = ref(30)
const planoRenovacaoInput = ref('BASICO')
const metodoRenovacaoInput = ref('Multicaixa Express')
const loadingRenovacao = ref(false)

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const abrirModalTeste = (emp) => {
  empresaParaTeste.value = emp
  diasTesteInput.value = emp.dias_teste || 30
}

const confirmarPrazoTeste = () => {
  const dias = parseInt(diasTesteInput.value)
  if (isNaN(dias) || dias <= 0) {
    toast.warning('Informe um número válido de dias (maior que 0).')
    return
  }
  emit('estender-teste', empresaParaTeste.value.id, dias)
  empresaParaTeste.value = null
}

const abrirModalRenovacao = (emp) => {
  empresaParaRenovar.value = emp
  valorMensalidadeInput.value = emp.valor_mensalidade || 15000
  diasRenovacaoInput.value = 30
  planoRenovacaoInput.value = emp.plano === 'TESTE' ? 'BASICO' : emp.plano
  metodoRenovacaoInput.value = 'Multicaixa Express'
}

const confirmarRenovacao = async () => {
  if (!empresaParaRenovar.value) return
  try {
    loadingRenovacao.value = true
    const res = await axios.post(`/api/saas/empresas/${empresaParaRenovar.value.id}/renovar`, {
      valor: Number(valorMensalidadeInput.value || 15000),
      dias: Number(diasRenovacaoInput.value || 30),
      plano: planoRenovacaoInput.value,
      metodo: metodoRenovacaoInput.value
    })
    toast.success(res.data?.mensagem || 'Mensalidade confirmada e loja renovada!')
    empresaParaRenovar.value = null
    emit('atualizar')
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao renovar mensalidade.')
  } finally {
    loadingRenovacao.value = false
  }
}

const totalRecebidoSaas = computed(() => {
  return props.empresas.reduce((sum, e) => sum + (e.total_pago_saas || 0), 0)
})

const empresasFiltradas = computed(() => {
  return props.empresas.filter(emp => {
    const matchStatus = filtroStatus.value === 'TODAS' || 
      (filtroStatus.value === 'ATIVAS' && emp.ativo) ||
      (filtroStatus.value === 'BLOQUEADAS' && !emp.ativo)

    const termo = busca.value.toLowerCase().trim()
    const matchBusca = !termo ||
      emp.nome.toLowerCase().includes(termo) ||
      emp.telefone_dono.toLowerCase().includes(termo) ||
      (emp.dono_username && emp.dono_username.toLowerCase().includes(termo)) ||
      (emp.dono_nome && emp.dono_nome.toLowerCase().includes(termo))

    return matchStatus && matchBusca
  })
})

const totalEmpresas = computed(() => props.empresas.length)
const totalAtivas = computed(() => props.empresas.filter(e => e.ativo).length)
const totalSuspensas = computed(() => props.empresas.filter(e => !e.ativo).length)
const faturamentoGlobal = computed(() => {
  return props.empresas.reduce((sum, e) => sum + (e.faturado_total || 0), 0)
})

const whatsappUrl = (tel) => {
  if (!tel) return '#'
  const clean = tel.replace(/\D/g, '')
  return `https://wa.me/${clean}`
}
</script>

<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
    
    <!-- Topo / Cabeçalho SaaS Master -->
    <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-900 border border-purple-500/30 p-5 rounded-2xl shadow-xl shadow-purple-500/5">
      <div>
        <div class="flex items-center gap-2">
          <span class="text-xs font-black uppercase tracking-wider px-2 py-0.5 rounded bg-purple-500/10 text-purple-400 border border-purple-500/20">
            Painel SuperAdmin SaaS
          </span>
          <h2 class="text-lg font-black text-white">Gestão Central de Empresas & Subscrições</h2>
        </div>
        <p class="text-xs text-slate-400 mt-1">
          Controle todas as lojas clientes, crie novas contas de Donos, gerencie planos e suspenda acessos com 1 clique.
        </p>
      </div>

      <div class="flex items-center gap-2 flex-wrap">
        <button
          @click="isModalMinhaSenhaOpen = true"
          class="px-3.5 py-2.5 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-amber-300 rounded-xl transition-all border border-slate-700 flex items-center gap-1.5 active:scale-95"
          title="Alterar a tua própria palavra-passe de SuperAdmin"
        >
          <span>🔐</span> Minha Senha
        </button>
        <button 
          @click="emit('atualizar')" 
          :disabled="loading"
          class="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 rounded-xl transition-all border border-slate-700 flex items-center gap-1.5 active:scale-95"
        >
          <span>🔄</span> {{ loading ? 'A Carregar...' : 'Atualizar' }}
        </button>
        <button 
          @click="emit('abrir-modal-nova-empresa')" 
          class="px-4 py-2.5 bg-purple-600 hover:bg-purple-500 text-xs font-black text-white rounded-xl transition-all shadow-lg shadow-purple-600/20 flex items-center gap-1.5 active:scale-95"
        >
          <span>➕</span> Nova Loja Cliente
        </button>
      </div>
    </div>

    <!-- Banner de Receita SaaS & Alertas de Vencimento -->
    <div class="flex flex-wrap items-center justify-between gap-3 bg-slate-900/70 border border-slate-800 px-5 py-3 rounded-2xl text-xs">
      <div class="flex items-center gap-4 flex-wrap">
        <span>💰 Receita Recebida em Mensalidades: <strong class="text-emerald-400 font-black">{{ formatKz(totalRecebidoSaas) }}</strong></span>
        <span class="text-slate-700">|</span>
        <span>🛡️ Anti-Fraude: <strong class="text-teal-400">Sessão Única Ativa (1 dispositivo por utilizador)</strong></span>
      </div>
      <span v-if="lojasAVencer > 0" class="px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30 font-black text-[11px]">
        ⚠️ {{ lojasAVencer }} {{ lojasAVencer === 1 ? 'loja vence' : 'lojas vencem' }} em breve
      </span>
    </div>

    <!-- Cards de Métricas SaaS -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-slate-900 border border-slate-800 p-4 rounded-2xl">
        <span class="text-[10px] text-slate-400 uppercase font-black tracking-wider block mb-1">Total de Empresas</span>
        <div class="text-2xl font-black text-white">{{ totalEmpresas }}</div>
        <span class="text-[11px] text-slate-500">Lojas cadastradas na plataforma</span>
      </div>

      <div class="bg-slate-900 border border-slate-800 p-4 rounded-2xl">
        <span class="text-[10px] text-emerald-400 uppercase font-black tracking-wider block mb-1">Lojas Ativas</span>
        <div class="text-2xl font-black text-emerald-400">{{ totalAtivas }}</div>
        <span class="text-[11px] text-slate-500">Acesso liberado & faturando</span>
      </div>

      <div class="bg-slate-900 border border-slate-800 p-4 rounded-2xl">
        <span class="text-[10px] text-rose-400 uppercase font-black tracking-wider block mb-1">Lojas Suspensas</span>
        <div class="text-2xl font-black text-rose-400">{{ totalSuspensas }}</div>
        <span class="text-[11px] text-slate-500">Acesso bloqueado por pagamento</span>
      </div>

      <div class="bg-slate-900 border border-slate-800 p-4 rounded-2xl">
        <span class="text-[10px] text-purple-400 uppercase font-black tracking-wider block mb-1">Faturação Movimentada</span>
        <div class="text-xl sm:text-2xl font-black text-purple-400 truncate">{{ formatKz(faturamentoGlobal) }}</div>
        <span class="text-[11px] text-slate-500">Volume total em todas as lojas</span>
      </div>
    </div>

    <!-- Barra de Filtros e Busca -->
    <div class="flex flex-col sm:flex-row items-center justify-between gap-3">
      <div class="relative w-full sm:w-80">
        <span class="absolute left-3.5 top-3 text-slate-500 text-xs">🔍</span>
        <input 
          type="text"
          v-model="busca"
          placeholder="Pesquisar loja, proprietário, telefone..."
          class="w-full bg-slate-900 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-purple-500"
        />
      </div>

      <div class="flex items-center gap-1.5 bg-slate-950 p-1 rounded-xl border border-slate-800 w-full sm:w-auto">
        <button
          @click="filtroStatus = 'TODAS'"
          class="px-3 py-1.5 text-xs font-bold rounded-lg transition-all"
          :class="filtroStatus === 'TODAS' ? 'bg-purple-600 text-white' : 'text-slate-400 hover:text-white'"
        >
          Todas ({{ totalEmpresas }})
        </button>
        <button
          @click="filtroStatus = 'ATIVAS'"
          class="px-3 py-1.5 text-xs font-bold rounded-lg transition-all"
          :class="filtroStatus === 'ATIVAS' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'"
        >
          Ativas ({{ totalAtivas }})
        </button>
        <button
          @click="filtroStatus = 'BLOQUEADAS'"
          class="px-3 py-1.5 text-xs font-bold rounded-lg transition-all"
          :class="filtroStatus === 'BLOQUEADAS' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'"
        >
          Suspensas ({{ totalSuspensas }})
        </button>
      </div>
    </div>

    <!-- Lista de Lojas Clientes -->
    <div class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-xl divide-y divide-slate-800">
      
      <div v-if="!empresasFiltradas || empresasFiltradas.length === 0" class="py-16 text-center text-slate-500 text-xs">
        Nenhuma empresa encontrada com os critérios selecionados.
      </div>

      <div 
        v-for="emp in empresasFiltradas" 
        :key="emp.id"
        class="p-5 hover:bg-slate-800/40 transition-colors flex flex-col lg:flex-row lg:items-center justify-between gap-4"
      >
        <!-- Dados da Empresa & Dono -->
        <div class="space-y-1.5 flex-1 min-w-0">
          <div class="flex items-center gap-2.5 flex-wrap">
            <span class="text-base font-black text-white">#{{ emp.id }} {{ emp.nome }}</span>
            <span 
              class="text-[10px] uppercase font-black px-2 py-0.5 rounded-full"
              :class="emp.ativo ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'"
            >
              {{ emp.ativo ? '✓ Ativa' : '⚠️ Suspensa' }}
            </span>
            <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-purple-500/10 text-purple-300 border border-purple-500/20">
              🏷️ {{ emp.plano_display }}
            </span>
            <!-- Detalhe do Prazo de Teste se for Plano TESTE -->
            <span 
              v-if="emp.plano === 'TESTE'"
              class="text-[10px] font-bold px-2 py-0.5 rounded flex items-center gap-1"
              :class="emp.teste_expirado ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/10 text-amber-300 border border-amber-500/20'"
            >
              <span v-if="emp.data_expiracao_teste">⏳ {{ emp.teste_expirado ? 'Teste Expirado' : (emp.dias_restantes_teste + ' dias restantes') }} (Válido até {{ emp.data_expiracao_teste }})</span>
              <span v-else>⏳ Teste: {{ emp.dias_teste || 14 }} dias (definir prazo)</span>
            </span>
            <span class="text-xs text-slate-400">
              Criada em: {{ emp.created_at }}
            </span>
          </div>

          <div class="text-xs text-slate-300 flex flex-wrap items-center gap-x-4 gap-y-1 pt-1">
            <span>
              <strong class="text-slate-400">Dono:</strong> 
              <span class="text-white font-bold ml-1">{{ emp.dono_nome || emp.dono_username }}</span> 
              <span class="text-emerald-400 font-mono ml-1">(@{{ emp.dono_username }})</span>
            </span>
            <span>
              <strong class="text-slate-400">WhatsApp:</strong> 
              <a 
                :href="whatsappUrl(emp.telefone_dono)" 
                target="_blank" 
                class="text-emerald-400 hover:underline font-bold ml-1 inline-flex items-center gap-1"
              >
                {{ emp.telefone_dono }} <span>💬</span>
              </a>
            </span>
            <span v-if="emp.endereco">
              <strong class="text-slate-400">Local:</strong> {{ emp.endereco }}
            </span>
          </div>

          <div class="text-[11px] text-slate-400 flex items-center gap-3 pt-1 flex-wrap">
            <span>Caixas: <strong class="text-slate-200">{{ emp.total_usuarios }} / {{ emp.max_usuarios }}</strong></span>
            <span>•</span>
            <span>Vendas: <strong class="text-slate-200">{{ emp.total_vendas }}</strong></span>
            <span>•</span>
            <span>Faturado: <strong class="text-emerald-400">{{ formatKz(emp.faturado_total) }}</strong></span>
            <span v-if="emp.ultimo_acesso">• 👀 Último acesso: <strong class="text-slate-200">{{ emp.ultimo_acesso }}</strong></span>
            <span v-else>• 👀 <span class="text-slate-500">Sem acesso recente</span></span>
            <span v-if="emp.data_proxima_renovacao">• 📅 Renovação: <strong class="text-amber-300">{{ emp.data_proxima_renovacao }}</strong></span>
            <span v-if="emp.slug">• <a :href="`/loja/${emp.slug}`" target="_blank" class="text-teal-400 hover:underline font-bold">🛍️ Catálogo</a></span>
          </div>
        </div>

        <!-- Ações do SuperAdmin -->
        <div class="flex items-center gap-2 pt-3 lg:pt-0 border-t lg:border-t-0 border-slate-800 flex-wrap">
          <!-- Botão Modo Suporte (Entrar como Loja) -->
          <button
            @click="emit('entrar-como-loja', emp.id)"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border bg-indigo-500/15 hover:bg-indigo-500 text-indigo-300 hover:text-white border-indigo-500/30 flex items-center gap-1.5 active:scale-95"
            title="Entrar no painel desta loja em Modo Suporte (sem alterar a senha da cliente)"
          >
            <span>👁️ Entrar (Suporte)</span>
          </button>

          <!-- Botão Gerir Conta (Reset Senha, Editar, Utilizadores, Eliminar) -->
          <button
            @click="empresaParaGerir = emp"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700 flex items-center gap-1.5 active:scale-95"
            title="Resetar senhas, editar dados/limites, ver utilizadores ou eliminar loja"
          >
            <span>⚙️ Gerir Conta</span>
          </button>

          <!-- Botão Cobrar Renovação (WhatsApp) se vence em breve -->
          <button
            v-if="emp.vence_em_breve"
            @click="cobrarRenovacaoWhatsApp(emp)"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border bg-amber-500/15 hover:bg-amber-500 text-amber-300 hover:text-slate-950 border-amber-500/30 flex items-center gap-1 active:scale-95"
            title="Enviar aviso de renovação no WhatsApp"
          >
            <span>💬 Cobrar</span>
          </button>

          <!-- Botão Renovar Mensalidade (Pago) -->
          <button
            @click="abrirModalRenovacao(emp)"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border bg-emerald-500/15 hover:bg-emerald-500 text-emerald-300 hover:text-slate-950 border-emerald-500/30 flex items-center gap-1.5 active:scale-95"
            title="Registar pagamento de mensalidade e renovar assinatura"
          >
            <span>💳 Renovar</span>
          </button>

          <!-- Botão Definir / Prolongar Prazo de Teste -->
          <button 
            @click="abrirModalTeste(emp)"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border bg-purple-500/10 hover:bg-purple-500 text-purple-300 hover:text-slate-950 border-purple-500/30 flex items-center gap-1.5 active:scale-95"
            title="Definir dias de teste grátis para esta loja"
          >
            <span>⏳ Teste</span>
          </button>

          <!-- Botão Toggle Ativo / Suspender -->
          <button 
            @click="emit('toggle-status-empresa', emp.id)"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border flex items-center gap-1 active:scale-95"
            :class="emp.ativo 
              ? 'bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white border-rose-500/20' 
              : 'bg-emerald-500/10 hover:bg-emerald-500 text-emerald-400 hover:text-slate-950 border-emerald-500/20'"
            :title="emp.ativo ? 'Suspender acesso da loja' : 'Liberar acesso da loja'"
          >
            <span>{{ emp.ativo ? '🔒 Bloquear' : '🔓 Ativar' }}</span>
          </button>
        </div>

      </div>

    </div>

    <!-- Modal Prazo de Teste -->
    <div v-if="empresaParaTeste" class="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-slate-900 border border-slate-800 w-full max-w-md rounded-2xl p-6 shadow-2xl space-y-4">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <h3 class="font-black text-sm text-white">⏳ Definir Prazo de Teste — {{ empresaParaTeste.nome }}</h3>
          <button @click="empresaParaTeste = null" class="text-slate-400 hover:text-white font-bold">✕</button>
        </div>
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="d in [7, 14, 30, 45, 60, 90]"
            :key="d"
            type="button"
            @click="diasTesteInput = d"
            class="px-3 py-1.5 rounded-lg text-xs font-bold border"
            :class="Number(diasTesteInput) === d ? 'bg-purple-600 text-white border-purple-500' : 'bg-slate-950 border-slate-800 text-slate-400'"
          >
            {{ d }} dias
          </button>
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">Total de dias a contar de hoje</label>
          <input v-model="diasTesteInput" type="number" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm font-black text-purple-300 focus:outline-none focus:border-purple-500" />
        </div>
        <div class="flex justify-end gap-2">
          <button @click="empresaParaTeste = null" class="px-4 py-2 bg-slate-800 text-slate-300 rounded-xl text-xs font-bold">Cancelar</button>
          <button @click="confirmarPrazoTeste" class="px-5 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-xl text-xs font-black">Confirmar Prazo</button>
        </div>
      </div>
    </div>

    <!-- Modal Renovar Mensalidade (Pago) -->
    <div v-if="empresaParaRenovar" class="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-slate-900 border border-emerald-500/30 w-full max-w-md rounded-2xl p-6 shadow-2xl space-y-4">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <h3 class="font-black text-sm text-white">💳 Confirmar Mensalidade — {{ empresaParaRenovar.nome }}</h3>
          <button @click="empresaParaRenovar = null" class="text-slate-400 hover:text-white font-bold">✕</button>
        </div>

        <div class="grid grid-cols-2 gap-3 text-xs">
          <div>
            <label class="block font-bold text-slate-400 mb-1">Valor Recebido (Kz)</label>
            <input v-model="valorMensalidadeInput" type="number" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-emerald-400 font-black focus:outline-none" />
          </div>
          <div>
            <label class="block font-bold text-slate-400 mb-1">Dias Renovados</label>
            <select v-model="diasRenovacaoInput" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-white font-bold focus:outline-none">
              <option :value="30">30 dias (Mensal)</option>
              <option :value="90">90 dias (Trimestral)</option>
              <option :value="365">365 dias (Anual)</option>
            </select>
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3 text-xs">
          <div>
            <label class="block font-bold text-slate-400 mb-1">Plano Contratado</label>
            <select v-model="planoRenovacaoInput" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-white font-bold focus:outline-none">
              <option value="BASICO">Básico (1 Caixa)</option>
              <option value="PRO">Pro (até 3 Caixas)</option>
              <option value="ILIMITADO">Ilimitado</option>
            </select>
          </div>
          <div>
            <label class="block font-bold text-slate-400 mb-1">Método</label>
            <select v-model="metodoRenovacaoInput" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-white font-bold focus:outline-none">
              <option value="Multicaixa Express">Multicaixa Express</option>
              <option value="Transferência Bancária">Transferência Bancária</option>
              <option value="Dinheiro Vivo">Dinheiro Vivo</option>
            </select>
          </div>
        </div>

        <div class="flex justify-end gap-2 pt-2">
          <button @click="empresaParaRenovar = null" class="px-4 py-2 bg-slate-800 text-slate-300 rounded-xl text-xs font-bold">Cancelar</button>
          <button @click="confirmarRenovacao" :disabled="loadingRenovacao" class="px-5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-xl text-xs font-black">
            {{ loadingRenovacao ? 'A Registar...' : '✓ Confirmar Pagamento' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Modal Completo: Gerir Conta da Loja (Editar, Reset Senhas, Utilizadores, Eliminar) -->
    <GerirContaSaasModal
      :empresa="empresaParaGerir"
      @close="empresaParaGerir = null"
      @atualizar="emit('atualizar')"
    />

    <!-- Modal Alterar Própria Senha do SuperAdmin -->
    <div v-if="isModalMinhaSenhaOpen" class="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-slate-900 border border-amber-500/30 w-full max-w-md rounded-2xl p-6 shadow-2xl space-y-4">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <h3 class="font-black text-sm text-white">🔐 Alterar Minha Palavra-Passe (SuperAdmin)</h3>
          <button @click="isModalMinhaSenhaOpen = false" class="text-slate-400 hover:text-white font-bold">✕</button>
        </div>
        <div class="space-y-3 text-xs">
          <div>
            <label class="block font-bold text-slate-400 mb-1">Palavra-passe Atual</label>
            <input v-model="senhaAtualInput" type="password" placeholder="••••••••" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-amber-500" />
          </div>
          <div>
            <label class="block font-bold text-slate-400 mb-1">Nova Palavra-passe (mín. 4 caracteres)</label>
            <input v-model="novaMinhaSenhaInput" type="password" placeholder="Nova senha forte..." class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-amber-500" />
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <button @click="isModalMinhaSenhaOpen = false" class="px-4 py-2 bg-slate-800 text-slate-300 rounded-xl text-xs font-bold">Cancelar</button>
          <button @click="alterarMinhaSenha" :disabled="loadingMinhaSenha" class="px-5 py-2 bg-amber-500 hover:bg-amber-400 text-slate-950 rounded-xl text-xs font-black">
            {{ loadingMinhaSenha ? 'A Guardar...' : 'Salvar Nova Senha' }}
          </button>
        </div>
      </div>
    </div>

  </div>
</template>
