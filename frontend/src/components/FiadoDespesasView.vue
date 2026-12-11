<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'
import { toast } from '../utils/toast'

const props = defineProps({
  empresaNome: String
})

const emit = defineEmits(['atualizar-resumo'])

const abaInterna = ref('fiado') // 'fiado', 'entregas', 'despesas'
const loading = ref(false)

// --- FIADO / SINAIS ---
const fiados = ref([])
const novoFiado = ref({
  cliente_nome: '',
  cliente_telefone: '',
  descricao_itens: '',
  valor_total: null,
  valor_pago: 0,
  data_limite: '',
  observacao: ''
})
const modalPagarFiado = ref(null)
const valorReceberInput = ref(null)

// --- DESPESAS FIXAS ---
const despesas = ref([])
const novaDespesa = ref({
  categoria: 'RENDA',
  descricao: '',
  valor: null,
  data_despesa: new Date().toISOString().slice(0, 10)
})

// --- ENTREGAS / DELIVERY ---
const entregas = ref([])

const formatKz = (val) => Number(val || 0).toLocaleString('pt-AO') + ' Kz'

const carregarTudo = async () => {
  loading.value = true
  try {
    const [resFiados, resDespesas, resEntregas] = await Promise.all([
      axios.get('/api/fiados').catch(() => ({ data: [] })),
      axios.get('/api/despesas').catch(() => ({ data: [] })),
      axios.get('/api/entregas').catch(() => ({ data: [] }))
    ])
    fiados.value = resFiados.data || []
    despesas.value = resDespesas.data || []
    entregas.value = resEntregas.data || []
  } finally {
    loading.value = false
  }
}

const totalFiadoAberto = computed(() =>
  fiados.value.filter(f => f.status === 'ABERTO').reduce((acc, f) => acc + Number(f.valor_restante || 0), 0)
)
const totalDespesas = computed(() =>
  despesas.value.reduce((acc, d) => acc + Number(d.valor || 0), 0)
)

const registarFiado = async () => {
  if (!novoFiado.value.cliente_nome.trim() || !novoFiado.value.descricao_itens.trim() || !novoFiado.value.valor_total) {
    toast.warning('Preencha o nome do cliente, artigos e valor total.')
    return
  }
  try {
    const res = await axios.post('/api/fiados', {
      ...novoFiado.value,
      valor_total: Number(novoFiado.value.valor_total),
      valor_pago: Number(novoFiado.value.valor_pago || 0),
      data_limite: novoFiado.value.data_limite || null
    })
    toast.success(res.data?.mensagem || 'Conta registada!')
    novoFiado.value = { cliente_nome: '', cliente_telefone: '', descricao_itens: '', valor_total: null, valor_pago: 0, data_limite: '', observacao: '' }
    await carregarTudo()
    emit('atualizar-resumo')
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao registar fiado/sinal.')
  }
}

const abrirModalPagamento = (f) => {
  modalPagarFiado.value = f
  valorReceberInput.value = f.valor_restante
}

const confirmarPagamentoFiado = async () => {
  if (!modalPagarFiado.value || !valorReceberInput.value || Number(valorReceberInput.value) <= 0) {
    toast.warning('Informe um valor válido maior que 0 Kz.')
    return
  }
  try {
    const res = await axios.post(`/api/fiados/${modalPagarFiado.value.id}/pagar`, {
      valor_recebido: Number(valorReceberInput.value)
    })
    toast.success(res.data?.mensagem || 'Pagamento registado!')
    modalPagarFiado.value = null
    await carregarTudo()
    emit('atualizar-resumo')
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao registar pagamento.')
  }
}

const cobrarNoWhatsApp = (f) => {
  const tel = (f.cliente_telefone || '').replace(/\D/g, '')
  if (!tel) {
    toast.warning('Este cliente não tem número de WhatsApp registado.')
    return
  }
  const telFinal = tel.startsWith('244') ? tel : `244${tel}`
  const msg = `Olá *${f.cliente_nome}*! 👋\nPassamos da loja *${props.empresaNome || 'nossa loja'}* para lembrar com simpatia sobre o saldo pendente de *${formatKz(f.valor_restante)}* referente a: _${f.descricao_itens}_.\n\nQuando puder fazer o pagamento por Multicaixa Express ou no balcão, avise-nos. Muito obrigado! 🙏`
  window.open(`https://wa.me/${telFinal}?text=${encodeURIComponent(msg)}`, '_blank')
}

const registarDespesa = async () => {
  if (!novaDespesa.value.descricao.trim() || !novaDespesa.value.valor) {
    toast.warning('Informe a descrição e o valor da despesa.')
    return
  }
  try {
    const res = await axios.post('/api/despesas', {
      ...novaDespesa.value,
      valor: Number(novaDespesa.value.valor)
    })
    toast.success(res.data?.mensagem || 'Despesa registada!')
    novaDespesa.value.descricao = ''
    novaDespesa.value.valor = null
    await carregarTudo()
    emit('atualizar-resumo')
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao registar despesa.')
  }
}

const eliminarDespesa = async (id) => {
  try {
    await axios.delete(`/api/despesas/${id}`)
    toast.info('Despesa removida.')
    await carregarTudo()
    emit('atualizar-resumo')
  } catch (err) {
    toast.error('Erro ao eliminar despesa.')
  }
}

const mudarEstadoEntrega = async (vendaId, novoEstado) => {
  try {
    const res = await axios.post(`/api/entregas/${vendaId}/estado`, { estado_entrega: novoEstado })
    toast.success(res.data?.mensagem || 'Estado atualizado!')
    await carregarTudo()
    emit('atualizar-resumo')
  } catch (err) {
    toast.error('Erro ao atualizar estado da entrega.')
  }
}

onMounted(carregarTudo)
</script>

<template>
  <div class="space-y-5">
    <!-- Navegação Interna -->
    <div class="flex flex-wrap items-center gap-2">
      <button
        type="button"
        @click="abaInterna = 'fiado'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all border"
        :class="abaInterna === 'fiado' ? 'bg-amber-500 text-slate-950 border-amber-400 font-black' : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'"
      >
        📒 Fiado & Sinais ({{ fiados.filter(f => f.status === 'ABERTO').length }} em aberto)
      </button>

      <button
        type="button"
        @click="abaInterna = 'entregas'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all border"
        :class="abaInterna === 'entregas' ? 'bg-purple-600 text-white border-purple-500 font-black' : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'"
      >
        🛵 Entregas / Motoqueiros ({{ entregas.filter(e => e.estado_entrega !== 'ENTREGUE').length }} pendentes)
      </button>

      <button
        type="button"
        @click="abaInterna = 'despesas'"
        class="px-4 py-2 rounded-xl text-xs font-bold transition-all border"
        :class="abaInterna === 'despesas' ? 'bg-rose-600 text-white border-rose-500 font-black' : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'"
      >
        💸 Despesas Fixas ({{ formatKz(totalDespesas) }})
      </button>
    </div>

    <!-- SECÇÃO 1: FIADO & SINAIS -->
    <div v-if="abaInterna === 'fiado'" class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <!-- Formulário Novo Fiado / Sinal -->
      <div class="lg:col-span-4 bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
        <h3 class="text-sm font-black text-white flex items-center gap-2 pb-2 border-b border-slate-800">
          <span>➕</span> Novo Fiado / Reserva com Sinal
        </h3>

        <input v-model="novoFiado.cliente_nome" type="text" placeholder="Nome do Cliente *" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500" />
        <input v-model="novoFiado.cliente_telefone" type="text" placeholder="WhatsApp do Cliente (ex: 923123456)" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500" />
        <textarea v-model="novoFiado.descricao_itens" rows="2" placeholder="Artigos levados ou reservados *" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-white focus:outline-none focus:border-amber-500 resize-none"></textarea>

        <div class="grid grid-cols-2 gap-2.5">
          <div>
            <label class="block text-[10px] font-bold text-slate-400 mb-1">Valor Total (Kz) *</label>
            <input v-model="novoFiado.valor_total" type="number" placeholder="15000" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white font-bold focus:outline-none focus:border-amber-500" />
          </div>
          <div>
            <label class="block text-[10px] font-bold text-slate-400 mb-1">Sinal Já Pago (Kz)</label>
            <input v-model="novoFiado.valor_pago" type="number" placeholder="0" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-emerald-400 font-bold focus:outline-none focus:border-emerald-500" />
          </div>
        </div>

        <div>
          <label class="block text-[10px] font-bold text-slate-400 mb-1">Data Prevista para Pagar (Opcional)</label>
          <input v-model="novoFiado.data_limite" type="date" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500" />
        </div>

        <button @click="registarFiado" class="w-full py-3 bg-amber-500 hover:bg-amber-400 text-slate-950 font-black rounded-xl text-xs shadow-lg active:scale-95 transition-all">
          💾 Registar Conta / Sinal
        </button>
      </div>

      <!-- Lista de Contas -->
      <div class="lg:col-span-8 bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="text-sm font-black text-white">Contas de Clientes (Fiado & Sinais)</h3>
            <p class="text-[11px] text-slate-400">Total a receber em aberto: <strong class="text-amber-400">{{ formatKz(totalFiadoAberto) }}</strong></p>
          </div>
        </div>

        <div v-if="fiados.length === 0" class="py-12 text-center text-slate-500 text-xs">
          Nenhuma conta de fiado ou reserva registada.
        </div>

        <div v-else class="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
          <div
            v-for="f in fiados"
            :key="f.id"
            class="bg-slate-950 border border-slate-800 rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          >
            <div class="space-y-1">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-black text-xs text-white">{{ f.cliente_nome }}</span>
                <span
                  class="text-[10px] font-black uppercase px-2 py-0.5 rounded-full"
                  :class="f.status === 'PAGO' ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/15 text-amber-400 border border-amber-500/30'"
                >
                  {{ f.status === 'PAGO' ? '✓ Liquidado' : `Falta ${formatKz(f.valor_restante)}` }}
                </span>
                <span v-if="f.data_limite" class="text-[10px] text-slate-400">📅 Prazo: {{ f.data_limite }}</span>
              </div>
              <p class="text-xs text-slate-300">{{ f.descricao_itens }}</p>
              <div class="text-[10px] text-slate-500">
                Total: {{ formatKz(f.valor_total) }} • Pago: <strong class="text-emerald-400">{{ formatKz(f.valor_pago) }}</strong> • {{ f.created_at }}
              </div>
            </div>

            <div v-if="f.status === 'ABERTO'" class="flex items-center gap-2 shrink-0">
              <button
                @click="abrirModalPagamento(f)"
                class="px-3 py-1.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-[11px] active:scale-95 transition-all"
              >
                💵 Receber
              </button>
              <button
                @click="cobrarNoWhatsApp(f)"
                class="px-3 py-1.5 bg-emerald-500/15 hover:bg-emerald-500 text-emerald-400 hover:text-slate-950 border border-emerald-500/30 font-bold rounded-xl text-[11px] active:scale-95 transition-all"
                title="Enviar lembrete educado no WhatsApp"
              >
                💬 Cobrar
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- SECÇÃO 2: ENTREGAS / DELIVERY -->
    <div v-if="abaInterna === 'entregas'" class="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
      <div class="pb-3 border-b border-slate-800">
        <h3 class="text-sm font-black text-white">🛵 Controlo de Entregas & Motoqueiros</h3>
        <p class="text-xs text-slate-400">Acompanhe as encomendas marcadas como Delivery no balcão</p>
      </div>

      <div v-if="entregas.length === 0" class="py-12 text-center text-slate-500 text-xs">
        Ainda não existem vendas com entrega (Delivery) registadas. Marque "🛵 Entrega / Motoqueiro" no carrinho do Balcão.
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="v in entregas"
          :key="v.id"
          class="bg-slate-950 border border-slate-800 rounded-2xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-3"
        >
          <div class="space-y-1">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-black text-xs text-white">Encomenda #{{ v.id }}</span>
              <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-purple-500/15 text-purple-300 border border-purple-500/30">
                {{ v.canal_venda }}
              </span>
              <span
                class="text-[10px] font-black uppercase px-2 py-0.5 rounded-full"
                :class="v.estado_entrega === 'ENTREGUE' ? 'bg-emerald-500/15 text-emerald-400' : v.estado_entrega === 'EM_ENTREGA' ? 'bg-blue-500/15 text-blue-400' : 'bg-amber-500/15 text-amber-400'"
              >
                {{ v.estado_entrega }}
              </span>
            </div>
            <div class="text-xs text-slate-300">
              📍 <strong>Destino:</strong> {{ v.endereco_entrega || 'Não especificado' }} • Taxa: <strong class="text-amber-400">{{ formatKz(v.taxa_entrega) }}</strong>
            </div>
            <div class="text-[11px] text-slate-400">
              Total: <strong class="text-emerald-400">{{ formatKz(v.total) }}</strong> • {{ v.data_hora }}
            </div>
          </div>

          <div class="flex items-center gap-1.5 shrink-0">
            <button
              @click="mudarEstadoEntrega(v.id, 'PENDENTE')"
              class="px-2.5 py-1.5 rounded-lg text-[10px] font-bold border"
              :class="v.estado_entrega === 'PENDENTE' ? 'bg-amber-500 text-slate-950 border-amber-400' : 'bg-slate-900 border-slate-700 text-slate-400'"
            >
              ⏳ Pendente
            </button>
            <button
              @click="mudarEstadoEntrega(v.id, 'EM_ENTREGA')"
              class="px-2.5 py-1.5 rounded-lg text-[10px] font-bold border"
              :class="v.estado_entrega === 'EM_ENTREGA' ? 'bg-blue-600 text-white border-blue-500' : 'bg-slate-900 border-slate-700 text-slate-400'"
            >
              🛵 Em Rota
            </button>
            <button
              @click="mudarEstadoEntrega(v.id, 'ENTREGUE')"
              class="px-2.5 py-1.5 rounded-lg text-[10px] font-bold border"
              :class="v.estado_entrega === 'ENTREGUE' ? 'bg-emerald-500 text-slate-950 border-emerald-400' : 'bg-slate-900 border-slate-700 text-slate-400'"
            >
              ✓ Entregue
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- SECÇÃO 3: DESPESAS FIXAS -->
    <div v-if="abaInterna === 'despesas'" class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <div class="lg:col-span-4 bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
        <h3 class="text-sm font-black text-white pb-2 border-b border-slate-800">➕ Lançar Despesa Fixa</h3>
        <div>
          <label class="block text-[10px] font-bold text-slate-400 mb-1">Categoria</label>
          <select v-model="novaDespesa.categoria" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none">
            <option value="RENDA">Renda / Aluguer</option>
            <option value="ENERGIA">Energia / Gerador / Combustível</option>
            <option value="AGUA">Água</option>
            <option value="INTERNET">Internet / Telefone</option>
            <option value="SALARIOS">Salários / Equipa</option>
            <option value="FORNECEDOR">Fornecedor / Transporte</option>
            <option value="OUTROS">Outras Despesas</option>
          </select>
        </div>
        <input v-model="novaDespesa.descricao" type="text" placeholder="Ex: Renda da loja mês de Dezembro *" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-rose-500" />
        <div class="grid grid-cols-2 gap-2.5">
          <div>
            <label class="block text-[10px] font-bold text-slate-400 mb-1">Valor (Kz) *</label>
            <input v-model="novaDespesa.valor" type="number" placeholder="50000" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-rose-400 font-bold focus:outline-none" />
          </div>
          <div>
            <label class="block text-[10px] font-bold text-slate-400 mb-1">Data</label>
            <input v-model="novaDespesa.data_despesa" type="date" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none" />
          </div>
        </div>
        <button @click="registarDespesa" class="w-full py-3 bg-rose-600 hover:bg-rose-500 text-white font-black rounded-xl text-xs shadow-lg active:scale-95 transition-all">
          💾 Registar Despesa Fixa
        </button>
      </div>

      <div class="lg:col-span-8 bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
        <div class="pb-2 border-b border-slate-800">
          <h3 class="text-sm font-black text-white">Histórico de Despesas Fixas</h3>
          <p class="text-[11px] text-slate-400">Estas despesas são descontadas automaticamente para calcular o teu <strong>Lucro Líquido Real</strong>.</p>
        </div>

        <div v-if="despesas.length === 0" class="py-10 text-center text-slate-500 text-xs">
          Nenhuma despesa fixa lançada ainda.
        </div>

        <div v-else class="divide-y divide-slate-800/60 max-h-[420px] overflow-y-auto">
          <div v-for="d in despesas" :key="d.id" class="py-3 flex items-center justify-between gap-3">
            <div>
              <div class="flex items-center gap-2">
                <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-slate-800 text-slate-300">{{ d.categoria_display }}</span>
                <span class="text-xs font-bold text-white">{{ d.descricao }}</span>
              </div>
              <div class="text-[10px] text-slate-500 mt-0.5">📅 {{ d.data_despesa }}</div>
            </div>
            <div class="flex items-center gap-3">
              <span class="text-xs font-black text-rose-400">-{{ formatKz(d.valor) }}</span>
              <button @click="eliminarDespesa(d.id)" class="text-xs text-slate-500 hover:text-rose-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal Receber Pagamento de Fiado -->
    <div v-if="modalPagarFiado" class="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-slate-900 border border-slate-800 w-full max-w-sm rounded-2xl p-5 shadow-2xl space-y-4">
        <div class="flex items-center justify-between pb-2 border-b border-slate-800">
          <h3 class="text-sm font-black text-white">💵 Registar Pagamento</h3>
          <button @click="modalPagarFiado = null" class="text-slate-400 hover:text-white font-bold">✕</button>
        </div>
        <div class="text-xs text-slate-300 space-y-1">
          <div>Cliente: <strong class="text-white">{{ modalPagarFiado.cliente_nome }}</strong></div>
          <div>Saldo em aberto: <strong class="text-amber-400">{{ formatKz(modalPagarFiado.valor_restante) }}</strong></div>
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-400 mb-1">Valor Recebido Agora (Kz)</label>
          <input v-model="valorReceberInput" type="number" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm font-black text-emerald-400 focus:outline-none focus:border-emerald-500" />
        </div>
        <div class="flex justify-end gap-2">
          <button @click="modalPagarFiado = null" class="px-4 py-2 bg-slate-800 text-slate-300 rounded-xl text-xs font-bold">Cancelar</button>
          <button @click="confirmarPagamentoFiado" class="px-5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-xl text-xs font-black">Confirmar</button>
        </div>
      </div>
    </div>
  </div>
</template>
