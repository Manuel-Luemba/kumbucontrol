<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  vendas: Array,
  isDono: Boolean,
  loading: Boolean,
  caixaStatus: Object
})

const emit = defineEmits(['atualizar', 'abrir-talao', 'abrir-cancelamento'])

const filtroStatus = ref('TODAS')
const filtroTurno = ref('TODOS') // 'TODOS' ou 'TURNO_ATUAL'
const busca = ref('')

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const vendasFiltradas = computed(() => {
  if (!props.vendas) return []
  return props.vendas.filter(v => {
    const matchStatus = filtroStatus.value === 'TODAS' || v.status === filtroStatus.value
    
    // Filtro por turno atual
    let matchTurno = true
    if (filtroTurno.value === 'TURNO_ATUAL' && props.caixaStatus?.sessao_id) {
      matchTurno = v.sessao_id === props.caixaStatus.sessao_id
    }

    const termo = busca.value.toLowerCase()
    const matchBusca = !termo || 
      String(v.id).includes(termo) ||
      (v.operador && v.operador.toLowerCase().includes(termo)) ||
      (v.forma_pagamento && v.forma_pagamento.toLowerCase().includes(termo)) ||
      (v.itens && v.itens.some(it => it.nome_produto.toLowerCase().includes(termo)))

    return matchStatus && matchTurno && matchBusca
  })
})

const totalFaturadoFiltrado = computed(() => {
  return vendasFiltradas.value
    .filter(v => v.status === 'CONCLUIDA')
    .reduce((sum, v) => sum + v.total, 0)
})

const exportarCSV = () => {
  if (!vendasFiltradas.value.length) {
    alert('Não existem vendas para exportar no filtro atual.')
    return
  }

  const cabecalhos = ['ID Venda', 'Data e Hora', 'Operador', 'Turno Caixa', 'Forma Pagamento', 'Total Facturado (Kz)', 'Pago Dinheiro (Kz)', 'Pago TPA (Kz)', 'Estado', 'Produtos Vendidos']
  
  const linhas = vendasFiltradas.value.map(v => {
    const artigosStr = (v.itens || []).map(i => `${i.quantidade}x ${i.nome_produto}`).join(' + ')
    return [
      `#${v.id}`,
      `"${v.data_hora}"`,
      `"${v.operador || ''}"`,
      `"Turno #${v.sessao_id || ''}"`,
      `"${v.forma_pagamento}"`,
      v.total,
      v.valor_dinheiro || 0,
      v.valor_tpa || 0,
      v.status,
      `"${artigosStr.replace(/"/g, '""')}"`
    ].join(';')
  })

  const csvConteudo = '\uFEFF' + [cabecalhos.join(';'), ...linhas].join('\r\n')
  const blob = new Blob([csvConteudo], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.setAttribute('href', url)
  link.setAttribute('download', `kumbucontrol_vendas_${new Date().toISOString().slice(0, 10)}.csv`)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
    
    <!-- Topo / Cabeçalho -->
    <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-900 border border-slate-800 p-5 rounded-2xl shadow-lg">
      <div>
        <div class="flex items-center gap-2">
          <span class="text-xs font-black uppercase tracking-wider px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
            Balcão & Caixa
          </span>
          <h2 class="text-lg font-black text-white">Histórico de Vendas & Recibos</h2>
        </div>
        <p class="text-xs text-slate-400 mt-1">
          Consulte as vendas efetuadas, filtre por turno de caixa e reimprima talões térmicos.
        </p>
      </div>

      <div class="flex items-center gap-2">
        <button 
          @click="exportarCSV" 
          class="px-3.5 py-2 bg-emerald-600/20 hover:bg-emerald-600 text-emerald-400 hover:text-slate-950 text-xs font-bold rounded-xl transition-all border border-emerald-500/30 flex items-center gap-1.5 active:scale-95"
          title="Descarregar tabela de vendas formatada para Microsoft Excel"
        >
          <span>📥</span> Exportar Excel (CSV)
        </button>

        <button 
          @click="emit('atualizar')" 
          :disabled="loading"
          class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 rounded-xl transition-all border border-slate-700 flex items-center gap-1.5"
        >
          <span>🔄</span> {{ loading ? 'A Carregar...' : 'Atualizar Vendas' }}
        </button>
      </div>
    </div>

    <!-- Barra de Filtros e Busca -->
    <div class="flex flex-col lg:flex-row items-center justify-between gap-3">
      
      <!-- Busca rápida -->
      <div class="relative w-full lg:w-80">
        <span class="absolute left-3.5 top-3 text-slate-500 text-xs">🔍</span>
        <input 
          type="text"
          v-model="busca"
          placeholder="Pesquisar por nº de venda, operador, produto..."
          class="w-full bg-slate-900 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
        />
      </div>

      <!-- Filtros: Turno e Status -->
      <div class="flex flex-wrap items-center gap-2 w-full lg:w-auto">
        
        <!-- Filtro por Turno Atual -->
        <div v-if="caixaStatus?.sessao_id" class="flex items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
          <button
            @click="filtroTurno = 'TODOS'"
            class="px-2.5 py-1.5 text-xs font-bold rounded-lg transition-all"
            :class="filtroTurno === 'TODOS' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'"
          >
            Todas as Sessões
          </button>
          <button
            @click="filtroTurno = 'TURNO_ATUAL'"
            class="px-2.5 py-1.5 text-xs font-bold rounded-lg transition-all flex items-center gap-1"
            :class="filtroTurno === 'TURNO_ATUAL' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'"
          >
            <span>🏷️</span> Turno Atual (#{{ caixaStatus.sessao_id }})
          </button>
        </div>

        <!-- Abas de Status -->
        <div class="flex items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
          <button
            @click="filtroStatus = 'TODAS'"
            class="px-2.5 py-1.5 text-xs font-bold rounded-lg transition-all"
            :class="filtroStatus === 'TODAS' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'"
          >
            Todas
          </button>
          <button
            @click="filtroStatus = 'CONCLUIDA'"
            class="px-2.5 py-1.5 text-xs font-bold rounded-lg transition-all"
            :class="filtroStatus === 'CONCLUIDA' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'"
          >
            ✅ Concluídas
          </button>
          <button
            @click="filtroStatus = 'CANCELADA'"
            class="px-2.5 py-1.5 text-xs font-bold rounded-lg transition-all"
            :class="filtroStatus === 'CANCELADA' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'"
          >
            ❌ Canceladas
          </button>
        </div>

      </div>

    </div>

    <!-- Tabela / Lista de Vendas -->
    <div class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
      
      <div v-if="!vendasFiltradas || vendasFiltradas.length === 0" class="py-16 text-center text-slate-500 text-xs">
        Nenhuma venda encontrada para os filtros selecionados.
      </div>

      <div v-else class="divide-y divide-slate-800">
        <div 
          v-for="v in vendasFiltradas" 
          :key="v.id"
          class="p-4 sm:p-5 hover:bg-slate-800/40 transition-colors flex flex-col md:flex-row md:items-center justify-between gap-4"
        >
          <!-- Informações Gerais da Venda -->
          <div class="space-y-1.5 flex-1 min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-sm font-black text-white">Venda #{{ v.id }}</span>
              <span 
                class="text-[10px] uppercase font-black px-2 py-0.5 rounded-full"
                :class="v.status === 'CONCLUIDA' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'"
              >
                {{ v.status === 'CONCLUIDA' ? '✓ Concluída' : '⚠️ Cancelada' }}
              </span>
              <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                💳 {{ v.forma_pagamento }}
              </span>
              <span v-if="v.sessao_id" class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-950 text-slate-400 border border-slate-800">
                Caixa #{{ v.sessao_id }}
              </span>
              <span class="text-xs text-slate-400">
                🕒 {{ v.data_hora }}
              </span>
              <span class="text-xs text-slate-500">
                (Op: {{ v.operador }})
              </span>
            </div>

            <!-- Discriminação dos Produtos Vendidos -->
            <div class="text-xs text-slate-300 flex flex-wrap items-center gap-1.5 pt-1">
              <span class="text-slate-500 text-[11px] font-semibold">Itens:</span>
              <span 
                v-for="it in v.itens" 
                :key="it.id"
                class="bg-slate-950 px-2 py-0.5 rounded-md border border-slate-800 text-[11px] text-slate-300"
              >
                <strong>{{ it.quantidade }}x</strong> {{ it.nome_produto }}
                <span class="text-slate-500 ml-0.5">({{ formatKz(it.subtotal) }})</span>
              </span>
            </div>

            <!-- Detalhe de Troco ou Pagamento Misto -->
            <div v-if="v.forma_pagamento === 'MISTO'" class="text-[11px] text-amber-400 pt-0.5">
              🔀 Pagamento Dividido: <strong>{{ formatKz(v.valor_dinheiro) }}</strong> em Dinheiro + <strong>{{ formatKz(v.valor_tpa) }}</strong> em TPA
            </div>
            <div v-else-if="v.troco && v.troco > 0" class="text-[11px] text-slate-400 pt-0.5">
              💵 Entregue: {{ formatKz(v.valor_entregue) }} | Troco: <strong class="text-amber-400">{{ formatKz(v.troco) }}</strong>
            </div>

            <!-- Motivo de Cancelamento se existir -->
            <div v-if="v.status === 'CANCELADA'" class="text-[11px] text-rose-400 bg-rose-500/10 border border-rose-500/20 rounded-lg p-2 mt-2">
              <strong>Motivo do Cancelamento:</strong> {{ v.motivo_cancelamento || 'Sem motivo detalhado' }}
            </div>
          </div>

          <!-- Total e Botões de Ação -->
          <div class="flex items-center justify-between md:justify-end gap-3 pt-3 md:pt-0 border-t md:border-t-0 border-slate-800">
            <div class="text-left md:text-right">
              <span class="text-[10px] text-slate-400 uppercase font-bold tracking-wider block">Valor Total</span>
              <span 
                class="text-base sm:text-lg font-black"
                :class="v.status === 'CONCLUIDA' ? 'text-emerald-400' : 'text-slate-500 line-through'"
              >
                {{ formatKz(v.total) }}
              </span>
            </div>

            <div class="flex items-center gap-2">
              <!-- Botão Ver / Imprimir Talão -->
              <button 
                @click="emit('abrir-talao', v)"
                class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl border border-slate-700 flex items-center gap-1.5 transition-all shadow-sm active:scale-95"
                title="Ver e Imprimir Comprovativo Térmico"
              >
                <span>🧾</span> <span class="hidden sm:inline">Talão</span>
              </button>

              <!-- Botão Cancelar Venda (apenas se CONCLUIDA e se for DONO) -->
              <button 
                v-if="v.status === 'CONCLUIDA' && isDono"
                @click="emit('abrir-cancelamento', v)"
                class="px-3 py-2 bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white text-xs font-bold rounded-xl border border-rose-500/20 flex items-center gap-1.5 transition-all shadow-sm active:scale-95"
                title="Estornar venda e repor stock (Acesso exclusivo do Dono)"
              >
                <span>❌</span> <span class="hidden sm:inline">Cancelar</span>
              </button>
            </div>
          </div>

        </div>
      </div>

    </div>

  </div>
</template>
