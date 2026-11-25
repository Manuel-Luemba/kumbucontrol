<script setup>
import { ref, computed } from 'vue'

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
  'estender-teste'
])

const busca = ref('')
const filtroStatus = ref('TODAS') // 'TODAS', 'ATIVAS', 'BLOQUEADAS'

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const estenderTeste = (emp) => {
  const input = prompt(
    `⏳ DEFINIR PRAZO DE TESTE - ${emp.nome}\n\nQuantos dias de teste pretende conceder a esta loja a contar de hoje?\n(Ex: digite 30 para 1 mês de teste, 45 para 45 dias, 60 para 2 meses, etc.):`,
    emp.dias_teste || '30'
  )
  if (!input) return
  const dias = parseInt(input.trim())
  if (isNaN(dias) || dias <= 0) {
    alert('Por favor, informe um número válido de dias (maior que 0).')
    return
  }
  emit('estender-teste', emp.id, dias)
}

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

      <div class="flex items-center gap-2.5">
        <button 
          @click="emit('atualizar')" 
          :disabled="loading"
          class="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 rounded-xl transition-all border border-slate-700 flex items-center gap-1.5 active:scale-95"
        >
          <span>🔄</span> {{ loading ? 'A Carregar...' : 'Atualizar Lojas' }}
        </button>
        <button 
          @click="emit('abrir-modal-nova-empresa')" 
          class="px-4 py-2.5 bg-purple-600 hover:bg-purple-500 text-xs font-black text-white rounded-xl transition-all shadow-lg shadow-purple-600/20 flex items-center gap-1.5 active:scale-95"
        >
          <span>➕</span> Nova Loja Cliente
        </button>
      </div>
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

          <div class="text-[11px] text-slate-400 flex items-center gap-3 pt-1">
            <span>Caixas / Utilizadores: <strong class="text-slate-200">{{ emp.total_usuarios }} / {{ emp.max_usuarios }}</strong></span>
            <span>•</span>
            <span>Vendas Concluídas: <strong class="text-slate-200">{{ emp.total_vendas }}</strong></span>
            <span>•</span>
            <span>Total Faturado: <strong class="text-emerald-400">{{ formatKz(emp.faturado_total) }}</strong></span>
          </div>
        </div>

        <!-- Ações do SuperAdmin -->
        <div class="flex items-center gap-2 pt-3 lg:pt-0 border-t lg:border-t-0 border-slate-800 flex-wrap">
          <!-- Botão Definir / Prolongar Prazo de Teste -->
          <button 
            @click="estenderTeste(emp)"
            class="px-3 py-2 text-xs font-bold rounded-xl transition-all border bg-purple-500/10 hover:bg-purple-500 text-purple-300 hover:text-slate-950 border-purple-500/30 flex items-center gap-1.5 active:scale-95"
            title="Definir dias de teste grátis para esta loja"
          >
            <span>⏳ Prazo de Teste</span>
          </button>

          <!-- Botão Toggle Ativo / Suspender -->
          <button 
            @click="emit('toggle-status-empresa', emp.id)"
            class="px-3.5 py-2 text-xs font-bold rounded-xl transition-all border flex items-center gap-1.5 active:scale-95"
            :class="emp.ativo 
              ? 'bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white border-rose-500/20' 
              : 'bg-emerald-500/10 hover:bg-emerald-500 text-emerald-400 hover:text-slate-950 border-emerald-500/20'"
            :title="emp.ativo ? 'Suspender acesso da loja' : 'Liberar acesso da loja'"
          >
            <span>{{ emp.ativo ? '🔒 Bloquear Loja' : '🔓 Ativar Loja' }}</span>
          </button>
        </div>

      </div>

    </div>

  </div>
</template>
