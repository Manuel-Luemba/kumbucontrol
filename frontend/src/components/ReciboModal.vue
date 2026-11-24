<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  isOpen: Boolean,
  venda: Object,
  empresaNome: {
    type: String,
    default: 'KumbuControl - Comércio & Balcão'
  },
  empresaEndereco: {
    type: String,
    default: 'Luanda - Angola'
  },
  empresaTelefone: {
    type: String,
    default: '+244 923 000 000'
  }
})

const emit = defineEmits(['close'])

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const imprimir = () => {
  window.print()
}

// Envio de Talão Digital via WhatsApp ao Cliente
const enviarPorWhatsApp = () => {
  const input = prompt('Digite o número de WhatsApp do cliente (Ex: 923123456):')
  if (!input) return
  let tel = input.replace(/\D/g, '')
  if (!tel) return

  // Se tem 9 dígitos (ex: 923000000), adiciona o indicativo de Angola 244
  if (tel.length === 9) {
    tel = '244' + tel
  }

  const v = props.venda
  const itensTexto = (v.itens || []).map(i => `• ${i.quantidade}x ${i.nome_produto} (${formatKz(i.subtotal)})`).join('\n')

  let detalhePagamento = `💳 Forma: ${v.forma_pagamento}`
  if (v.forma_pagamento === 'MISTO') {
    detalhePagamento = `🔀 Pagamento Misto:\n  - Dinheiro: ${formatKz(v.valor_dinheiro)}\n  - TPA: ${formatKz(v.valor_tpa)}`
  }

  const mensagem = `🧾 *TALÃO DE COMPRA - ${props.empresaNome.toUpperCase()}*
📍 ${props.empresaEndereco}
📞 Tel: ${props.empresaTelefone}
━━━━━━━━━━━━━━━━━━
🔢 *Venda:* #${v.id}
🕒 *Data:* ${v.data_hora}
👤 *Operador:* ${v.operador || 'Caixa'}
━━━━━━━━━━━━━━━━━━
🛒 *ARTIGOS:*
${itensTexto}

💰 *TOTAL PAGO: ${formatKz(v.total)}*
${detalhePagamento}
${Number(v.troco || 0) > 0 ? `💵 Troco Devolvido: ${formatKz(v.troco)}` : ''}
━━━━━━━━━━━━━━━━━━
✨ _Obrigado pela preferência!_
_Processado por KumbuControl Angola_`

  const url = `https://wa.me/${tel}?text=${encodeURIComponent(mensagem)}`
  window.open(url, '_blank')
}
</script>

<template>
  <div v-if="isOpen && venda" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm overflow-y-auto">
    <div class="relative w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col max-h-[90vh]">
      
      <!-- Topo com Ações -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800 print:hidden">
        <h3 class="text-sm font-black text-white flex items-center gap-2">
          <span>🧾</span> Comprovativo / Talão de Venda
        </h3>
        <button 
          @click="emit('close')"
          class="w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-sm font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <!-- Área do Talão Térmico (estilo papel POS 80mm) -->
      <div id="area-recibo" class="mt-4 p-5 bg-white text-slate-900 rounded-2xl shadow-inner font-mono text-xs overflow-y-auto flex-1 select-all">
        
        <!-- Cabeçalho da Empresa -->
        <div class="text-center pb-3 border-b border-dashed border-slate-300">
          <div class="font-black text-base uppercase tracking-wider text-slate-950">{{ empresaNome }}</div>
          <div class="text-[11px] text-slate-600">{{ empresaEndereco }}</div>
          <div class="text-[11px] text-slate-600">Tel / WhatsApp: {{ empresaTelefone }}</div>
          <div class="text-[10px] text-slate-500 mt-1 uppercase font-bold tracking-widest">Documento Não Fiscal / Comprovativo Interno</div>
        </div>

        <!-- Meta Dados da Venda -->
        <div class="py-2.5 border-b border-dashed border-slate-300 text-[11px] space-y-0.5">
          <div class="flex justify-between">
            <span class="text-slate-600">Venda nº:</span>
            <span class="font-bold text-slate-950">#{{ venda.id }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-600">Data / Hora:</span>
            <span>{{ venda.data_hora }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-600">Operador:</span>
            <span class="font-semibold">{{ venda.operador }} (Caixa #{{ venda.sessao_id }})</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-600">Pagamento:</span>
            <span class="font-bold text-emerald-700 uppercase">{{ venda.forma_pagamento }}</span>
          </div>
          <div v-if="venda.cliente_nome" class="flex justify-between">
            <span class="text-slate-600">Cliente:</span>
            <span>{{ venda.cliente_nome }}</span>
          </div>
          <div v-if="venda.status === 'CANCELADA'" class="mt-1 p-1 bg-rose-100 text-rose-700 text-center font-bold text-[10px] uppercase rounded">
            ⚠️ VENDA CANCELADA: {{ venda.motivo_cancelamento || 'Sem motivo' }}
          </div>
        </div>

        <!-- Tabela de Itens -->
        <div class="py-2.5 border-b border-dashed border-slate-300">
          <table class="w-full text-left text-[11px]">
            <thead>
              <tr class="border-b border-slate-200 text-slate-500 text-[10px]">
                <th class="pb-1">QTD x ARTIGO</th>
                <th class="pb-1 text-right">UNIT.</th>
                <th class="pb-1 text-right">TOTAL</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              <tr v-for="item in venda.itens" :key="item.id" class="pt-1">
                <td class="py-1">
                  <span class="font-bold">{{ item.quantidade }}x</span> {{ item.nome_produto }}
                </td>
                <td class="py-1 text-right text-slate-600">
                  {{ formatKz(item.preco_unitario) }}
                </td>
                <td class="py-1 text-right font-bold text-slate-950">
                  {{ formatKz(item.subtotal) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Total Final e Detalhes de Troco/Misto -->
        <div class="pt-3 pb-2 text-[12px] border-b border-dashed border-slate-300 space-y-1.5">
          <div class="flex items-center justify-between text-[13px] font-black text-slate-950">
            <span>TOTAL PAGO:</span>
            <span>{{ formatKz(venda.total) }}</span>
          </div>
          
          <!-- Se Pagamento Misto -->
          <div v-if="venda.forma_pagamento === 'MISTO'" class="text-[11px] text-slate-700 pt-1 border-t border-dotted border-slate-300 space-y-0.5">
            <div class="flex justify-between">
              <span>• Em Dinheiro:</span>
              <span class="font-bold text-slate-900">{{ formatKz(venda.valor_dinheiro) }}</span>
            </div>
            <div class="flex justify-between">
              <span>• Em TPA / Multicaixa:</span>
              <span class="font-bold text-slate-900">{{ formatKz(venda.valor_tpa) }}</span>
            </div>
            <div v-if="venda.troco && Number(venda.troco) > 0" class="pt-1 border-t border-dotted border-slate-200 text-slate-900 space-y-0.5">
              <div v-if="venda.valor_entregue && venda.valor_entregue > venda.total" class="flex justify-between text-slate-600">
                <span>Nota Entregue (Dinheiro):</span>
                <span>{{ formatKz(venda.valor_entregue - venda.valor_tpa) }}</span>
              </div>
              <div class="flex justify-between font-bold">
                <span>Troco Devolvido:</span>
                <span class="text-amber-800">{{ formatKz(venda.troco) }}</span>
              </div>
            </div>
          </div>

          <!-- Se Pagamento em Dinheiro com Troco -->
          <div v-else-if="venda.forma_pagamento === 'DINHEIRO' && venda.troco && Number(venda.troco) > 0" class="text-[11px] text-slate-700 pt-1 border-t border-dotted border-slate-300 space-y-0.5">
            <div class="flex justify-between">
              <span>Valor Entregue:</span>
              <span>{{ formatKz(venda.valor_entregue) }}</span>
            </div>
            <div class="flex justify-between font-bold text-slate-950">
              <span>Troco Devolvido:</span>
              <span class="text-amber-800">{{ formatKz(venda.troco) }}</span>
            </div>
          </div>
        </div>

        <!-- Rodapé do Talão -->
        <div class="pt-4 text-center text-[10px] text-slate-500 space-y-1">
          <p class="font-bold text-slate-700">Obrigado pela preferência!</p>
          <p>Conserve este talão para conferência na saída.</p>
          <p class="text-[9px] text-slate-400">Processado por KumbuControl Angola</p>
        </div>

      </div>

      <!-- Botões de Ação -->
      <div class="mt-4 flex gap-2 print:hidden">
        <button 
          @click="imprimir"
          class="flex-1 py-3 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-xs transition-all flex items-center justify-center gap-1.5 shadow-lg shadow-emerald-500/20 active:scale-95"
        >
          <span>🖨️</span> Imprimir Talão
        </button>
        <button 
          @click="enviarPorWhatsApp"
          class="py-3 px-3.5 bg-emerald-600/20 hover:bg-emerald-600 text-emerald-400 hover:text-slate-950 font-bold border border-emerald-500/30 rounded-xl text-xs transition-all flex items-center gap-1.5 active:scale-95"
          title="Enviar comprovativo de venda para o WhatsApp do cliente"
        >
          <span>📲</span> WhatsApp
        </button>
        <button 
          @click="emit('close')"
          class="px-4 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs transition-all"
        >
          Fechar
        </button>
      </div>

    </div>
  </div>
</template>

<style>
@media print {
  body * {
    visibility: hidden;
  }
  #area-recibo, #area-recibo * {
    visibility: visible;
  }
  #area-recibo {
    position: absolute;
    left: 0;
    top: 0;
    width: 80mm !important;
    margin: 0 !important;
    padding: 10px !important;
    background: white !important;
    color: black !important;
    box-shadow: none !important;
  }
}
</style>
