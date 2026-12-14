<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'
import InstagramCommerceView from './InstagramCommerceView.vue'
import FiadoDespesasView from './FiadoDespesasView.vue'
import { toast } from '../utils/toast'

const props = defineProps({
  resumoDono: Object,
  equipa: Array,
  loading: Boolean,
  periodoAtivo: {
    type: String,
    default: 'hoje'
  }
})

const emit = defineEmits(['atualizar', 'mudar-periodo', 'abrir-talao', 'abrir-cancelamento', 'abrir-modal-operador'])

const subAba = ref('resumo') // 'resumo', 'fiado', 'catalogo', 'equipa', 'instagram'

const maxSerieGrafico = computed(() => {
  const serie = props.resumoDono?.serie_diaria || []
  const maxVal = Math.max(...serie.map(d => d.total || 0), 1)
  return maxVal
})

const urlCatalogoPublico = computed(() => {
  const slug = props.resumoDono?.empresa_slug || 'loja'
  const origin = typeof window !== 'undefined' ? window.location.origin : 'https://kumbucontrol.vercel.app'
  return `${origin}/loja/${slug}`
})

const copiarLinkCatalogo = () => {
  if (navigator.clipboard) {
    navigator.clipboard.writeText(urlCatalogoPublico.value)
    toast.success('Link do Catálogo Online copiado! Cole na Bio do Instagram ou envie no WhatsApp.')
  } else {
    toast.info(urlCatalogoPublico.value)
  }
}

const partilharCatalogoWhatsApp = () => {
  const msg = `✨ Veja todos os nossos produtos disponíveis com preços atualizados em Kwanzas no nosso Catálogo Online:\n👉 ${urlCatalogoPublico.value}\n\nEscolha os seus artigos e envie o pedido diretamente pelo WhatsApp! 🛍️`
  window.open(`https://wa.me/?text=${encodeURIComponent(msg)}`, '_blank')
}

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const exportarRelatorioPDF = () => {
  const r = props.resumoDono
  if (!r) {
    toast.warning('Aguarde o carregamento do resumo financeiro.')
    return
  }
  const win = window.open('', '_blank', 'width=900,height=700')
  if (!win) {
    toast.warning('Permita janelas pop-up no navegador para gerar o PDF.')
    return
  }
  const topRows = (r.produtos_mais_vendidos_hoje || []).slice(0, 15).map(
    (p, i) => `<tr><td>${i + 1}</td><td>${p.nome}</td><td>${p.categoria}</td><td style="text-align:center">${p.quantidade}</td><td style="text-align:right"><b>${formatKz(p.total_kz)}</b></td></tr>`
  ).join('') || '<tr><td colspan="5" style="text-align:center;color:#64748b">Sem vendas neste período</td></tr>'

  const html = `<!doctype html><html lang="pt-AO"><head><meta charset="utf-8"><title>Relatório Financeiro - ${r.empresa}</title>
  <style>
    body { font-family: Arial, sans-serif; color: #0f172a; padding: 28px; max-width: 820px; margin: auto; }
    .top { display:flex; justify-content:space-between; border-bottom:2px solid #10b981; padding-bottom:12px; margin-bottom:20px; }
    h1 { margin:0; font-size:20px; } .sub { color:#475569; font-size:12px; margin-top:4px; }
    .grid { display:grid; grid-template-columns: repeat(4, 1fr); gap:10px; margin-bottom:20px; }
    .card { border:1px solid #cbd5e1; border-radius:10px; padding:12px; background:#f8fafc; }
    .card span { font-size:10px; text-transform:uppercase; color:#64748b; display:block; font-weight:bold; }
    .card strong { font-size:16px; display:block; margin-top:4px; color:#0f172a; }
    .green { color:#059669 !important; } .red { color:#dc2626 !important; }
    table { width:100%; border-collapse:collapse; font-size:12px; margin-top:10px; }
    th, td { border-bottom:1px solid #e2e8f0; padding:8px; text-align:left; }
    th { background:#f1f5f9; font-size:11px; text-transform:uppercase; }
    .footer { margin-top:28px; font-size:11px; color:#64748b; text-align:center; border-top:1px solid #e2e8f0; padding-top:10px; }
  </style></head><body>
    <div class="top">
      <div><h1>📊 Relatório Financeiro — ${r.empresa}</h1><div class="sub">Período: <b>${(r.periodo || 'hoje').toUpperCase()}</b> • WhatsApp: ${r.telefone_dono || '-'}</div></div>
      <div style="text-align:right;font-size:11px;color:#475569">Gerado em:<br><b>${new Date().toLocaleString('pt-AO')}</b></div>
    </div>
    <div class="grid">
      <div class="card"><span>Faturação Total</span><strong class="green">${formatKz(r.total_faturado_hoje)}</strong></div>
      <div class="card"><span>Lucro Bruto</span><strong>${formatKz(r.lucro_estimado_hoje)}</strong></div>
      <div class="card"><span>Despesas Fixas</span><strong class="red">-${formatKz(r.total_despesas_fixas)}</strong></div>
      <div class="card"><span>Lucro Líquido Real</span><strong class="${(r.lucro_liquido || 0) >= 0 ? 'green' : 'red'}">${formatKz(r.lucro_liquido)}</strong></div>
    </div>
    <div class="grid" style="grid-template-columns: repeat(3, 1fr);">
      <div class="card"><span>Vendas Concluídas</span><strong>${r.total_vendas_hoje || 0}</strong></div>
      <div class="card"><span>Saídas de Caixa</span><strong>${formatKz(r.total_sangrias_hoje)}</strong></div>
      <div class="card"><span>Fiado em Aberto</span><strong>${formatKz(r.total_fiado_aberto)}</strong></div>
    </div>
    <h3 style="font-size:14px;margin-top:20px;">📦 Artigos Mais Vendidos</h3>
    <table><thead><tr><th>#</th><th>Produto</th><th>Categoria</th><th style="text-align:center">Qtd</th><th style="text-align:right">Total</th></tr></thead><tbody>${topRows}</tbody></table>
    <div class="footer">Emitido por <b>KumbuControl Angola</b> — Gestão Comercial & Controlo de Caixa Anti-Roubo</div>
    <script>window.onload = () => { window.print(); }<\/script>
  </body></html>`
  win.document.write(html)
  win.document.close()
}

// Redefinir Senha de Operador
const operadorSelecionadoParaSenha = ref(null)
const novaSenhaInput = ref('')
const loadingSenha = ref(false)
const isModalSenhaOpen = ref(false)

const abrirModalRedefinirSenha = (op) => {
  operadorSelecionadoParaSenha.value = op
  novaSenhaInput.value = ''
  isModalSenhaOpen.value = true
}

const confirmarRedefinicaoSenha = async () => {
  if (!novaSenhaInput.value || novaSenhaInput.value.trim().length < 4) {
    toast.warning('A palavra-passe deve ter pelo menos 4 caracteres.')
    return
  }
  try {
    loadingSenha.value = true
    const res = await axios.post(`/api/equipa/${operadorSelecionadoParaSenha.value.id}/redefinir-senha`, {
      nova_senha: novaSenhaInput.value.trim()
    })
    if (res.data.erro) {
      toast.error(res.data.erro)
      return
    }
    toast.success(res.data.mensagem)
    isModalSenhaOpen.value = false
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao redefinir palavra-passe.')
  } finally {
    loadingSenha.value = false
  }
}

// Exportar Resumo do Dia
const exportarResumoDia = () => {
  if (!props.resumoDono?.vendas_recentes?.length) {
    toast.warning('Ainda não existem vendas registadas neste período para exportar.')
    return
  }

  const cabecalhos = ['ID Venda', 'Data e Hora', 'Operador', 'Forma Pagamento', 'Total (Kz)', 'Dinheiro (Kz)', 'TPA (Kz)', 'Estado', 'Artigos']
  const linhas = props.resumoDono.vendas_recentes.map(v => {
    const artigosStr = (v.itens || []).map(i => `${i.quantidade}x ${i.nome_produto}`).join(' + ')
    return [
      `#${v.id}`,
      `"${v.data_hora}"`,
      `"${v.operador || ''}"`,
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
  link.setAttribute('download', `kumbucontrol_vendas_hoje_${new Date().toISOString().slice(0, 10)}.csv`)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
    
    <!-- Cabeçalho do Painel do Dono -->
    <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-900 border border-slate-800 p-5 rounded-2xl shadow-lg">
      <div>
        <div class="flex items-center gap-2">
          <span class="text-xs font-black uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            Dono & Auditoria
          </span>
          <span class="text-xs font-black px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
            {{ resumoDono?.plano || 'Plano' }}
          </span>
          <h2 class="text-lg font-black text-white">{{ resumoDono?.empresa || 'Minha Loja' }}</h2>
        </div>
        <p class="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
          <span>📱 Notificações WhatsApp enviadas para:</span>
          <strong class="text-slate-200">{{ resumoDono?.telefone_dono || '+244 923 000 000' }}</strong>
        </p>
      </div>

      <div class="flex items-center gap-2 flex-wrap">
        <button 
          @click="exportarRelatorioPDF" 
          class="px-3.5 py-2 bg-rose-600/20 hover:bg-rose-600 text-rose-300 hover:text-white text-xs font-bold rounded-xl transition-all border border-rose-500/30 flex items-center gap-1.5 active:scale-95"
          title="Gerar Relatório Executivo em PDF pronto para imprimir"
        >
          <span>📄</span> Relatório PDF
        </button>

        <button 
          @click="exportarResumoDia" 
          class="px-3.5 py-2 bg-emerald-600/20 hover:bg-emerald-600 text-emerald-400 hover:text-slate-950 text-xs font-bold rounded-xl transition-all border border-emerald-500/30 flex items-center gap-1.5 active:scale-95"
          title="Descarregar relatório de vendas de hoje em formato Excel"
        >
          <span>📥</span> Excel (CSV)
        </button>

        <button 
          @click="emit('abrir-modal-operador')" 
          class="px-3.5 py-2 bg-blue-600 hover:bg-blue-500 text-xs font-bold text-white rounded-xl transition-all shadow-lg shadow-blue-600/20 flex items-center gap-1.5 active:scale-95"
        >
          <span>👤</span> + Adicionar Caixa
        </button>

        <button 
          @click="emit('atualizar')" 
          :disabled="loading"
          class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 rounded-xl transition-all border border-slate-700 flex items-center gap-1.5"
        >
          <span>🔄</span> {{ loading ? 'A Carregar...' : 'Atualizar Dados' }}
        </button>
      </div>
    </div>

    <!-- Sub-Abas do Painel do Dono -->
    <div class="flex items-center gap-2 border-b border-slate-800 pb-3 overflow-x-auto">
      <button 
        type="button"
        @click="subAba = 'resumo'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 shrink-0 active:scale-95"
        :class="subAba === 'resumo' ? 'bg-emerald-500 text-slate-950 shadow-md font-black' : 'text-slate-400 hover:text-white bg-slate-900 border border-slate-800'"
      >
        <span>📊</span> Resumo & Gráficos
      </button>

      <button 
        type="button"
        @click="subAba = 'fiado'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 shrink-0 active:scale-95"
        :class="subAba === 'fiado' ? 'bg-amber-500 text-slate-950 shadow-md font-black' : 'text-amber-400 hover:text-amber-300 bg-slate-900 border border-amber-500/20'"
      >
        <span>📒</span> Fiado, Entregas & Despesas
      </button>

      <button 
        type="button"
        @click="subAba = 'catalogo'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 shrink-0 active:scale-95"
        :class="subAba === 'catalogo' ? 'bg-teal-500 text-slate-950 shadow-md font-black' : 'text-teal-400 hover:text-teal-300 bg-slate-900 border border-teal-500/20'"
      >
        <span>🛍️</span> Catálogo Online (Bio)
      </button>

      <button 
        type="button"
        @click="subAba = 'equipa'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 shrink-0 active:scale-95"
        :class="subAba === 'equipa' ? 'bg-blue-600 text-white shadow-md font-black' : 'text-slate-400 hover:text-white bg-slate-900 border border-slate-800'"
      >
        <span>👥</span> Equipa & Caixas ({{ equipa?.length || 1 }})
      </button>

      <button 
        type="button"
        @click="subAba = 'instagram'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 shrink-0 active:scale-95"
        :class="subAba === 'instagram' ? 'bg-gradient-to-r from-purple-600 via-pink-600 to-amber-600 text-white shadow-lg shadow-pink-600/20 font-black' : 'text-pink-400 hover:text-pink-300 bg-slate-900 border border-pink-500/20'"
      >
        <span>📸</span> Instagram Bot
      </button>
    </div>

    <!-- ABA 1: RESUMO DO DIA E AUDITORIA -->
    <div v-show="subAba === 'resumo'" class="space-y-6">

    <!-- Filtro de Período Financeiro -->
    <div class="flex flex-wrap items-center justify-between gap-3 bg-slate-900/70 border border-slate-800 p-3 rounded-2xl">
      <div class="text-xs font-bold text-slate-400 flex items-center gap-2">
        <span>📅</span> Período do Relatório:
      </div>
      <div class="flex items-center gap-1.5 flex-wrap">
        <button
          v-for="p in [
            { id: 'hoje', lbl: 'Hoje' },
            { id: 'ontem', lbl: 'Ontem' },
            { id: '7dias', lbl: 'Últimos 7 dias' },
            { id: '30dias', lbl: '30 dias' },
            { id: 'mes', lbl: 'Este Mês' }
          ]"
          :key="p.id"
          type="button"
          @click="emit('mudar-periodo', p.id)"
          class="px-3 py-1.5 rounded-xl text-[11px] font-bold transition-all"
          :class="periodoAtivo === p.id ? 'bg-emerald-500 text-slate-950 font-black shadow-sm' : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'"
        >
          {{ p.lbl }}
        </button>
      </div>
    </div>

    <!-- Cards de Métricas Principais (4 Colunas) -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      
      <!-- Faturação do Dia -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 relative overflow-hidden">
        <span class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Vendas Hoje</span>
        <div class="text-xl sm:text-2xl font-black text-emerald-400 mt-1.5">
          {{ formatKz(resumoDono?.total_faturado_hoje) }}
        </div>
        <div class="text-[11px] text-slate-500 mt-1 flex items-center gap-2">
          <span>{{ resumoDono?.total_vendas_hoje || 0 }} concluídas</span>
          <span v-if="resumoDono?.total_vendas_canceladas_hoje" class="text-rose-400 font-bold">
            ({{ resumoDono.total_vendas_canceladas_hoje }} canc.)
          </span>
        </div>
      </div>

      <!-- Lucro Bruto Estimado -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 relative overflow-hidden">
        <span class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Lucro Bruto Estimado</span>
        <div class="text-xl sm:text-2xl font-black text-teal-400 mt-1.5">
          {{ formatKz(resumoDono?.lucro_estimado_hoje) }}
        </div>
        <div class="text-[11px] text-slate-500 mt-1">
          Baseado no custo dos artigos
        </div>
      </div>

      <!-- Saídas de Caixa / Despesas de Balcão -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 relative overflow-hidden">
        <span class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Saídas de Caixa</span>
        <div class="text-xl sm:text-2xl font-black text-amber-400 mt-1.5">
          {{ formatKz(resumoDono?.total_sangrias_hoje) }}
        </div>
        <div class="text-[11px] text-slate-500 mt-1">
          Despesas retiradas do caixa
        </div>
      </div>

      <!-- Limite de Caixas / Utilizadores -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 relative overflow-hidden">
        <span class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Equipa & Caixas</span>
        <div class="text-xl sm:text-2xl font-black text-blue-400 mt-1.5">
          {{ resumoDono?.total_usuarios || 1 }} / {{ resumoDono?.max_usuarios || 2 }}
        </div>
        <div class="text-[11px] text-slate-500 mt-1">
          Utilizadores permitidos no plano
        </div>
      </div>

    </div>

    <!-- SEÇÃO: O QUE SE VENDEU HOJE (PRODUTOS MAIS VENDIDOS & FORMAS DE PAGAMENTO) -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      
      <!-- Ranking dos Produtos Mais Vendidos Hoje (8 cols) -->
      <div class="lg:col-span-8 bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="font-black text-sm text-white flex items-center gap-2">
              <span>📦</span> O Que Se Vendeu Hoje (Ranking por Unidades)
            </h3>
            <p class="text-xs text-slate-400">Descubra os artigos de maior saída e faturados no balcão</p>
          </div>
        </div>

        <div class="mt-4 overflow-x-auto">
          <div v-if="!resumoDono?.produtos_mais_vendidos_hoje || resumoDono.produtos_mais_vendidos_hoje.length === 0" class="py-10 text-center text-slate-500 text-xs">
            Nenhum produto vendido até ao momento hoje.
          </div>

          <table v-else class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-slate-800 text-slate-500 uppercase text-[10px] tracking-wider">
                <th class="pb-2.5 font-bold">#</th>
                <th class="pb-2.5 font-bold">Produto</th>
                <th class="pb-2.5 font-bold">Categoria</th>
                <th class="pb-2.5 font-bold text-center">Qtd Vendida</th>
                <th class="pb-2.5 font-bold text-right">Total Faturado</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/60">
              <tr 
                v-for="(prod, idx) in resumoDono.produtos_mais_vendidos_hoje" 
                :key="prod.nome"
                class="hover:bg-slate-800/30 transition-colors"
              >
                <td class="py-2.5 font-bold text-slate-500">
                  <span 
                    class="w-5 h-5 rounded-full inline-flex items-center justify-center text-[10px] font-black"
                    :class="idx === 0 ? 'bg-amber-400 text-slate-950' : idx === 1 ? 'bg-slate-300 text-slate-950' : idx === 2 ? 'bg-amber-700 text-white' : 'bg-slate-800 text-slate-400'"
                  >
                    {{ idx + 1 }}
                  </span>
                </td>
                <td class="py-2.5 font-bold text-white">
                  {{ prod.nome }}
                </td>
                <td class="py-2.5 text-slate-400">
                  <span class="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-semibold">
                    {{ prod.categoria }}
                  </span>
                </td>
                <td class="py-2.5 text-center font-black text-emerald-400">
                  {{ prod.quantidade }} un
                </td>
                <td class="py-2.5 text-right font-black text-slate-200">
                  {{ formatKz(prod.total_kz) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Resumo por Meio de Pagamento (4 cols) -->
      <div class="lg:col-span-4 bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg flex flex-col justify-between">
        <div>
          <h3 class="font-black text-sm text-white flex items-center gap-2 pb-3 border-b border-slate-800">
            <span>💳</span> Faturação por Meio de Pagamento
          </h3>
          
          <div class="mt-4 space-y-3">
            <div class="bg-slate-950 p-3 rounded-xl border border-slate-800 flex justify-between items-center">
              <div class="flex items-center gap-2">
                <span class="text-base">💵</span>
                <div>
                  <div class="text-xs font-bold text-white">Dinheiro Vivo</div>
                  <div class="text-[10px] text-slate-500">Gaveta física</div>
                </div>
              </div>
              <span class="text-xs font-black text-emerald-400">
                {{ formatKz(resumoDono?.formas_pagamento_hoje?.DINHEIRO) }}
              </span>
            </div>

            <div class="bg-slate-950 p-3 rounded-xl border border-slate-800 flex justify-between items-center">
              <div class="flex items-center gap-2">
                <span class="text-base">💳</span>
                <div>
                  <div class="text-xs font-bold text-white">Multicaixa TPA</div>
                  <div class="text-[10px] text-slate-500">Terminal de cartões</div>
                </div>
              </div>
              <span class="text-xs font-black text-blue-400">
                {{ formatKz(resumoDono?.formas_pagamento_hoje?.TPA) }}
              </span>
            </div>

            <div class="bg-slate-950 p-3 rounded-xl border border-slate-800 flex justify-between items-center">
              <div class="flex items-center gap-2">
                <span class="text-base">📱</span>
                <div>
                  <div class="text-xs font-bold text-white">MCX Express</div>
                  <div class="text-[10px] text-slate-500">Pagamento móvel</div>
                </div>
              </div>
              <span class="text-xs font-black text-purple-400">
                {{ formatKz(resumoDono?.formas_pagamento_hoje?.EXPRESS) }}
              </span>
            </div>

            <div class="bg-slate-950 p-3 rounded-xl border border-slate-800 flex justify-between items-center">
              <div class="flex items-center gap-2">
                <span class="text-base">🏦</span>
                <div>
                  <div class="text-xs font-bold text-white">Transferência</div>
                  <div class="text-[10px] text-slate-500">Depósito bancário</div>
                </div>
              </div>
              <span class="text-xs font-black text-teal-400">
                {{ formatKz(resumoDono?.formas_pagamento_hoje?.TRANSFERENCIA) }}
              </span>
            </div>
          </div>
        </div>

        <div class="mt-4 pt-3 border-t border-slate-800/80 text-[11px] text-slate-500">
          * Os comprovativos do TPA e Express são conferidos à parte no fecho cego.
        </div>
      </div>

    </div>

    <!-- SEÇÃO: EXTRATO DE VENDAS RECENTES COM AÇÃO DE CANCELAMENTO PELO DONO -->
    <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
      <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between pb-3 border-b border-slate-800 gap-2">
        <div>
          <h3 class="font-black text-sm text-white flex items-center gap-2">
            <span>🧾</span> Extrato de Vendas do Dia (Inspeção & Controlo do Dono)
          </h3>
          <p class="text-xs text-slate-400">O Dono pode inspecionar cada talão e cancelar qualquer venda se necessário</p>
        </div>
      </div>

      <div class="mt-4 overflow-x-auto">
        <div v-if="!resumoDono?.vendas_recentes || resumoDono.vendas_recentes.length === 0" class="py-10 text-center text-slate-500 text-xs">
          Nenhuma venda registada hoje.
        </div>

        <div v-else class="divide-y divide-slate-800/60">
          <div 
            v-for="v in resumoDono.vendas_recentes" 
            :key="v.id"
            class="py-3 flex flex-col md:flex-row md:items-center justify-between gap-3 hover:bg-slate-800/20 px-2 rounded-xl transition-colors"
          >
            <div class="space-y-1">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-black text-xs text-white">Venda #{{ v.id }}</span>
                <span 
                  class="text-[10px] font-black uppercase px-2 py-0.5 rounded-full"
                  :class="v.status === 'CONCLUIDA' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'"
                >
                  {{ v.status === 'CONCLUIDA' ? '✓ Concluída' : '⚠️ Cancelada' }}
                </span>
                <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                  {{ v.forma_pagamento }}
                </span>
                <span class="text-[11px] text-slate-400">
                  {{ v.data_hora }}
                </span>
                <span class="text-[11px] text-slate-500">
                  (Op: {{ v.operador }})
                </span>
              </div>

              <!-- Itens da venda -->
              <div class="text-[11px] text-slate-300 flex flex-wrap gap-1">
                <span v-for="it in v.itens" :key="it.id" class="bg-slate-950 px-2 py-0.5 rounded border border-slate-800">
                  <strong>{{ it.quantidade }}x</strong> {{ it.nome_produto }}
                </span>
              </div>

              <div v-if="v.status === 'CANCELADA'" class="text-[10px] text-rose-400 bg-rose-500/10 p-1 rounded border border-rose-500/20">
                Cancelada: {{ v.motivo_cancelamento }}
              </div>
            </div>

            <div class="flex items-center justify-between md:justify-end gap-3">
              <span 
                class="text-sm font-black"
                :class="v.status === 'CONCLUIDA' ? 'text-emerald-400' : 'text-slate-500 line-through'"
              >
                {{ formatKz(v.total) }}
              </span>

              <div class="flex items-center gap-1.5">
                <button 
                  @click="emit('abrir-talao', v)"
                  class="px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-bold rounded-lg border border-slate-700 transition-all flex items-center gap-1"
                >
                  <span>🧾</span> Talão
                </button>
                <button 
                  v-if="v.status === 'CONCLUIDA'"
                  @click="emit('abrir-cancelamento', v)"
                  class="px-2.5 py-1.5 bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white text-xs font-bold rounded-lg border border-rose-500/20 transition-all flex items-center gap-1"
                >
                  <span>❌</span> Cancelar
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- SEÇÃO: AUDITORIA DE FECHOS CEGOS & WHATSAPP -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      
      <!-- Auditoria de Fechos (7 cols) -->
      <div class="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div class="pb-3 border-b border-slate-800">
          <h3 class="font-black text-sm text-white flex items-center gap-2">
            <span>🔒</span> Auditoria de Fechos de Caixa Cego
          </h3>
          <p class="text-xs text-slate-400">Conferência entre o dinheiro entregue pelo funcionário e o apurado pelo sistema</p>
        </div>

        <div class="mt-4 space-y-3">
          <div v-if="!resumoDono?.ultimas_quebras_caixa || resumoDono.ultimas_quebras_caixa.length === 0" class="py-10 text-center text-slate-500 text-xs">
            Nenhum fecho de caixa registado no histórico recente.
          </div>

          <div 
            v-for="q in resumoDono?.ultimas_quebras_caixa" 
            :key="q.sessao_id"
            class="p-3.5 rounded-xl border flex items-center justify-between transition-all"
            :class="q.quebra_detectada ? 'bg-rose-500/10 border-rose-500/30' : 'bg-emerald-500/10 border-emerald-500/30'"
          >
            <div>
              <div class="flex items-center gap-2">
                <span class="text-xs font-black" :class="q.quebra_detectada ? 'text-rose-400' : 'text-emerald-400'">
                  Caixa #{{ q.sessao_id }}
                </span>
                <span class="text-[11px] text-slate-300">por <strong>{{ q.operador }}</strong></span>
                <span 
                  class="text-[9px] font-bold px-2 py-0.5 rounded-full uppercase"
                  :class="q.quebra_detectada ? 'bg-rose-500/20 text-rose-300' : 'bg-emerald-500/20 text-emerald-300'"
                >
                  {{ q.quebra_detectada ? '🚨 Faltou Dinheiro' : '✅ Bateu Certo' }}
                </span>
              </div>
              <div class="text-[11px] text-slate-400 mt-1">
                Fechado em: {{ q.data }}
              </div>
              <div class="text-[10px] text-slate-500 mt-0.5">
                Esperado: {{ formatKz(q.total_sistema) }} | Entregue: {{ formatKz(q.total_declarado) }}
              </div>
            </div>

            <div class="text-right">
              <span class="text-[10px] uppercase font-bold block" :class="q.quebra_detectada ? 'text-rose-400' : 'text-emerald-400'">
                {{ q.quebra_detectada ? 'Quebra' : 'Diferença' }}
              </span>
              <span class="text-sm sm:text-base font-black" :class="q.quebra_detectada ? 'text-rose-400' : 'text-emerald-400'">
                {{ q.quebra_detectada ? '-' + formatKz(Math.abs(q.diferenca_total)) : '0 Kz' }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Simulador de Notificação no WhatsApp do Dono (5 cols) -->
      <div class="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div class="flex items-center gap-2 pb-3 border-b border-slate-800">
          <div class="w-7 h-7 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-sm font-bold">
            💬
          </div>
          <h3 class="font-black text-sm text-white">Como Chega no WhatsApp do Dono</h3>
        </div>

        <!-- Bolha estilo WhatsApp -->
        <div class="mt-4 bg-emerald-950/40 border border-emerald-800/40 rounded-2xl p-4 text-xs font-mono text-emerald-200 space-y-2 shadow-inner">
          <div class="flex items-center justify-between text-[10px] text-emerald-400 font-bold border-b border-emerald-800/30 pb-1">
            <span>KumbuControl Alerta</span>
            <span>Agora</span>
          </div>
          <p class="font-bold text-white">📊 Relatório de Fecho de Caixa</p>
          <p>🏪 Loja: {{ resumoDono?.empresa }}</p>
          <p>👤 Operador: António Caixa</p>
          <div class="my-1.5 border-t border-dashed border-emerald-800/40"></div>
          <p class="text-emerald-300">💰 Vendas Dinheiro: {{ formatKz(resumoDono?.formas_pagamento_hoje?.DINHEIRO || 0) }}</p>
          <p class="text-emerald-300">💳 Vendas TPA: {{ formatKz(resumoDono?.formas_pagamento_hoje?.TPA || 0) }}</p>
          <p v-if="resumoDono?.total_sangrias_hoje" class="text-amber-300 font-bold">
            💸 Saídas de Caixa: -{{ formatKz(resumoDono.total_sangrias_hoje) }}
          </p>
          <p class="text-emerald-300">📥 Total Entregue: {{ formatKz(resumoDono?.total_faturado_hoje) }}</p>
          <div class="my-1 border-t border-dashed border-emerald-800/40"></div>
          <p class="font-bold text-white">📦 Top Artigos Vendidos:</p>
          <div v-for="it in (resumoDono?.produtos_mais_vendidos_hoje || []).slice(0, 3)" :key="it.nome" class="text-[11px] text-emerald-300">
            • {{ it.quantidade }}x {{ it.nome }}
          </div>
          <p class="font-bold text-emerald-400 pt-1">✨ Caixa Bateu Certo!</p>
          <div class="text-right text-[9px] text-emerald-500/80 pt-1">
            Entregue ✓✓
          </div>
        </div>

        <p class="text-[11px] text-slate-500 mt-3 italic">
          O dono não precisa de instalar nenhum aplicativo. Tudo chega automaticamente pelo WhatsApp oficial do comerciante.
        </p>
      </div>

    </div>
    <!-- Gráfico de Evolução de Faturação + Indicadores Extras (Lucro Líquido, Fiado, Stock Parado) -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <!-- Gráfico de Barras Diárias (8 cols) -->
      <div class="lg:col-span-8 bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="font-black text-sm text-white flex items-center gap-2">
              <span>📈</span> Evolução Diária de Faturação
            </h3>
            <p class="text-[11px] text-slate-400">Comparativo diário de vendas concluídas na loja</p>
          </div>
          <div class="text-right">
            <span class="text-[10px] text-slate-400 uppercase font-bold block">Lucro Líquido (após Despesas Fixas)</span>
            <span class="text-sm font-black" :class="(resumoDono?.lucro_liquido || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'">
              {{ formatKz(resumoDono?.lucro_liquido) }}
            </span>
          </div>
        </div>

        <div class="mt-5 h-44 flex items-end gap-2 px-1">
          <div
            v-for="dia in (resumoDono?.serie_diaria || [])"
            :key="dia.data"
            class="flex-1 flex flex-col items-center gap-1.5 h-full justify-end group"
          >
            <span class="text-[9px] font-bold text-emerald-400 opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
              {{ formatKz(dia.total) }}
            </span>
            <div class="w-full bg-slate-950 rounded-t-lg overflow-hidden flex items-end h-32 border border-slate-800/60">
              <div
                class="w-full bg-gradient-to-t from-emerald-600 to-emerald-400 rounded-t-md transition-all duration-500"
                :style="{ height: Math.max(4, Math.round((dia.total / maxSerieGrafico) * 100)) + '%' }"
                :title="`${dia.data}: ${formatKz(dia.total)} (${dia.vendas} vendas)`"
              ></div>
            </div>
            <span class="text-[10px] font-bold text-slate-500">{{ dia.data }}</span>
          </div>
        </div>
      </div>

      <!-- Resumo Financeiro Extra & Stock Parado (4 cols) -->
      <div class="lg:col-span-4 bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg space-y-3">
        <h3 class="font-black text-sm text-white pb-2 border-b border-slate-800 flex items-center gap-2">
          <span>💡</span> Saúde Financeira & Alertas
        </h3>

        <div class="grid grid-cols-2 gap-2.5 text-xs">
          <div class="bg-slate-950 p-3 rounded-xl border border-slate-800">
            <span class="text-[10px] text-slate-400 block">Despesas Fixas</span>
            <strong class="text-rose-400 font-black">-{{ formatKz(resumoDono?.total_despesas_fixas) }}</strong>
          </div>
          <div class="bg-slate-950 p-3 rounded-xl border border-slate-800">
            <span class="text-[10px] text-slate-400 block">Fiado em Aberto</span>
            <strong class="text-amber-400 font-black">{{ formatKz(resumoDono?.total_fiado_aberto) }}</strong>
          </div>
        </div>

        <div class="bg-slate-950 p-3 rounded-xl border border-slate-800 space-y-1.5">
          <div class="text-[10px] font-black uppercase text-slate-400">Vendas por Canal</div>
          <div class="flex justify-between text-[11px]">
            <span class="text-slate-300">🏪 Balcão Físico</span>
            <strong class="text-white">{{ formatKz(resumoDono?.canais_venda?.BALCAO) }}</strong>
          </div>
          <div class="flex justify-between text-[11px]">
            <span class="text-pink-300">📸 Instagram / 💬 Zap</span>
            <strong class="text-pink-400">{{ formatKz((resumoDono?.canais_venda?.INSTAGRAM || 0) + (resumoDono?.canais_venda?.WHATSAPP || 0)) }}</strong>
          </div>
        </div>

        <div v-if="resumoDono?.produtos_parados?.length" class="bg-amber-500/5 border border-amber-500/20 rounded-xl p-3 space-y-1.5">
          <div class="text-[10px] font-black uppercase text-amber-400">⏳ Stock Parado (+30 dias sem venda)</div>
          <div v-for="pp in resumoDono.produtos_parados.slice(0, 3)" :key="pp.id" class="flex justify-between text-[11px]">
            <span class="text-slate-300 truncate pr-2">{{ pp.nome }} ({{ pp.stock_atual }} un)</span>
            <span class="text-amber-400 font-bold shrink-0">{{ formatKz(pp.capital_empatado) }}</span>
          </div>
        </div>
      </div>
    </div>

    </div>
    <!-- FIM DA ABA 1: RESUMO DO DIA E AUDITORIA -->

    <!-- ABA 1.5: FIADO, ENTREGAS & DESPESAS FIXAS -->
    <div v-show="subAba === 'fiado'">
      <FiadoDespesasView
        :empresaNome="resumoDono?.empresa"
        @atualizar-resumo="emit('atualizar')"
      />
    </div>

    <!-- ABA 1.8: CATÁLOGO ONLINE PÚBLICO (LINK NA BIO) -->
    <div v-show="subAba === 'catalogo'" class="space-y-5">
      <div class="bg-gradient-to-r from-teal-950/60 via-emerald-950/50 to-slate-900 border border-emerald-500/30 rounded-3xl p-6 shadow-xl space-y-4">
        <div class="flex items-center gap-3">
          <div class="w-12 h-12 rounded-2xl bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-2xl">
            🛍️
          </div>
          <div>
            <h3 class="text-base font-black text-white">Catálogo Online da Tua Loja (Link na Bio)</h3>
            <p class="text-xs text-slate-300">
              Partilha este link na Bio do Instagram e no estado do WhatsApp. As clientes veem as fotos, preços em Kwanzas e stock real do balcão e enviam o pedido já pronto no teu WhatsApp!
            </p>
          </div>
        </div>

        <div class="bg-slate-950 border border-slate-800 rounded-2xl p-4 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <input
            type="text"
            readonly
            :value="urlCatalogoPublico"
            class="flex-1 bg-transparent text-xs font-mono text-emerald-400 font-bold focus:outline-none select-all"
          />
          <div class="flex items-center gap-2 shrink-0">
            <button
              type="button"
              @click="copiarLinkCatalogo"
              class="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-white font-bold rounded-xl text-xs transition-all active:scale-95"
            >
              📋 Copiar Link
            </button>
            <a
              :href="urlCatalogoPublico"
              target="_blank"
              class="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-xs transition-all active:scale-95"
            >
              🔗 Abrir Montra
            </a>
            <button
              type="button"
              @click="partilharCatalogoWhatsApp"
              class="px-4 py-2.5 bg-emerald-600/20 hover:bg-emerald-600 text-emerald-300 hover:text-slate-950 border border-emerald-500/30 font-bold rounded-xl text-xs transition-all active:scale-95"
            >
              💬 Partilhar
            </button>
          </div>
        </div>

        <div class="text-[11px] text-slate-400">
          💡 <strong>Dica:</strong> Adicione fotos aos seus produtos no Balcão (botão <strong>✏️ Editar</strong> ou <strong>➕ Novo Produto</strong>) para deixar a sua montra irresistível!
        </div>
      </div>
    </div>

    <!-- ABA 2: EQUIPA & CAIXAS DA LOJA -->
    <div v-show="subAba === 'equipa'" class="space-y-6">
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="font-black text-sm text-white flex items-center gap-2">
              <span>👥</span> Equipa de Operadores & Caixas da Loja
            </h3>
            <p class="text-xs text-slate-400">
              Controlo de acessos individuais para auditoria anti-roubo de cada operador
            </p>
          </div>
          <button 
            @click="emit('abrir-modal-operador')"
            class="px-3.5 py-2 bg-blue-600 hover:bg-blue-500 text-xs font-bold text-white rounded-xl transition-all shadow-md active:scale-95 flex items-center gap-1.5"
          >
            <span>👤</span> + Novo Caixa
          </button>
        </div>

        <div class="mt-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <div 
            v-for="op in equipa" 
            :key="op.id"
            class="bg-slate-950 p-3.5 rounded-xl border border-slate-800 flex items-center justify-between"
          >
            <div class="flex items-center gap-2.5">
              <div class="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center font-bold text-xs text-slate-300">
                {{ (op.first_name || op.username)[0].toUpperCase() }}
              </div>
              <div>
                <div class="text-xs font-bold text-white">{{ op.first_name }} {{ op.last_name }}</div>
                <div class="text-[10px] text-slate-500 font-mono">@{{ op.username }}</div>
              </div>
            </div>
            <div class="flex items-center gap-2">
              <span 
                class="text-[10px] uppercase font-bold px-2 py-0.5 rounded-full"
                :class="op.cargo === 'DONO' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-blue-500/10 text-blue-400 border border-blue-500/20'"
              >
                {{ op.cargo }}
              </span>
              <button
                @click="abrirModalRedefinirSenha(op)"
                class="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-lg text-[10px] font-bold border border-slate-700 transition-all active:scale-95 flex items-center gap-1"
                title="Redefinir palavra-passe deste utilizador"
              >
                🔑 Senha
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
    <!-- FIM DA ABA 2: EQUIPA -->

    <!-- ABA 3: INSTAGRAM & VENDAS ONLINE -->
    <div v-show="subAba === 'instagram'">
      <InstagramCommerceView 
        :empresaNome="resumoDono?.empresa" 
        :telefoneDono="resumoDono?.telefone_dono" 
      />
    </div>
    <!-- FIM DA ABA 3: INSTAGRAM -->

    <!-- Modal de Redefinição de Senha do Operador -->
    <div 
      v-if="isModalSenhaOpen" 
      class="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-slate-900 border border-slate-800 w-full max-w-md rounded-2xl p-6 shadow-2xl space-y-4">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="font-black text-sm text-white flex items-center gap-2">
              <span>🔑</span> Redefinir Palavra-Passe
            </h3>
            <p class="text-xs text-slate-400">
              Utilizador: <strong class="text-emerald-400">@{{ operadorSelecionadoParaSenha?.username }}</strong> ({{ operadorSelecionadoParaSenha?.first_name }})
            </p>
          </div>
          <button 
            @click="isModalSenhaOpen = false" 
            class="text-slate-500 hover:text-white text-lg font-bold"
          >
            ✕
          </button>
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1.5">
            Nova Palavra-Passe (mínimo 4 caracteres)
          </label>
          <input 
            v-model="novaSenhaInput"
            type="password"
            placeholder="Digite a nova senha..."
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            @keyup.enter="confirmarRedefinicaoSenha"
          />
        </div>

        <div class="flex items-center justify-end gap-2 pt-2">
          <button 
            @click="isModalSenhaOpen = false"
            class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-300 rounded-xl transition-all"
          >
            Cancelar
          </button>
          <button 
            @click="confirmarRedefinicaoSenha"
            :disabled="loadingSenha"
            class="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-slate-950 rounded-xl transition-all shadow-lg shadow-emerald-600/20 disabled:opacity-50"
          >
            {{ loadingSenha ? 'A Gravar...' : 'Salvar Nova Senha' }}
          </button>
        </div>
      </div>
    </div>

  </div>
</template>
