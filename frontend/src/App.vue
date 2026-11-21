<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

import Navbar from './components/Navbar.vue'
import PosView from './components/PosView.vue'
import HistoricoVendasView from './components/HistoricoVendasView.vue'
import DonoDashboard from './components/DonoDashboard.vue'
import FechoCaixaModal from './components/FechoCaixaModal.vue'
import EntradaStockModal from './components/EntradaStockModal.vue'
import ReciboModal from './components/ReciboModal.vue'
import CancelarVendaModal from './components/CancelarVendaModal.vue'
import SangriaModal from './components/SangriaModal.vue'
import NovoProdutoModal from './components/NovoProdutoModal.vue'

const currentTab = ref('pos') // 'pos', 'vendas', 'dashboard'
const produtos = ref([])
const categorias = ref([])
const vendas = ref([])
const caixaStatus = ref({ aberto: false, sessao: null })
const resumoDono = ref(null)
const carrinho = ref([])

// Modais
const isFechoOpen = ref(false)
const isStockOpen = ref(false)
const isReciboOpen = ref(false)
const isCancelarOpen = ref(false)
const isSangriaOpen = ref(false)
const isNovoProdutoOpen = ref(false)

const vendaSelecionada = ref(null)
const notificacaoSucesso = ref(null)
const loadingAcao = ref(false)

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

const carregarDados = async (tentativas = 5) => {
  try {
    const [resProds, resCats, resCaixa, resDono, resVendas] = await Promise.all([
      axios.get('/api/produtos'),
      axios.get('/api/categorias'),
      axios.get('/api/caixa/atual'),
      axios.get('/api/dashboard/resumo'),
      axios.get('/api/vendas?limite=100')
    ])
    produtos.value = resProds.data
    categorias.value = resCats.data
    caixaStatus.value = resCaixa.data
    resumoDono.value = resDono.data
    vendas.value = resVendas.data
  } catch (err) {
    console.error('Erro ao conectar com KumbuControl API:', err)
    if (tentativas > 1) {
      setTimeout(() => carregarDados(tentativas - 1), 1500)
    }
  }
}

onMounted(() => {
  carregarDados()
})

// Gestão do Carrinho
const adicionarAoCarrinho = (produto) => {
  const itemExistente = carrinho.value.find(i => i.produto.id === produto.id)
  if (itemExistente) {
    if (itemExistente.quantidade < produto.stock_atual) {
      itemExistente.quantidade++
    }
  } else {
    carrinho.value.push({ produto, quantidade: 1 })
  }
}

const removerDoCarrinho = (produtoId) => {
  carrinho.value = carrinho.value.filter(i => i.produto.id !== produtoId)
}

const atualizarQtdCarrinho = (produtoId, novaQtd) => {
  if (novaQtd <= 0) {
    removerDoCarrinho(produtoId)
    return
  }
  const item = carrinho.value.find(i => i.produto.id === produtoId)
  if (item) {
    item.quantidade = novaQtd
  }
}

const limparCarrinho = () => {
  carrinho.value = []
}

// Finalizar Venda Atómica
const finalizarVenda = async (formaPagamento) => {
  try {
    loadingAcao.value = true
    const itens = carrinho.value.map(i => ({
      produto_id: i.produto.id,
      quantidade: i.quantidade
    }))

    const res = await axios.post('/api/vendas', {
      forma_pagamento: formaPagamento,
      itens
    })

    if (res.data.erro) {
      alert(res.data.erro)
      return
    }

    const vendaCriada = res.data.venda

    notificacaoSucesso.value = {
      titulo: 'Venda Concluída com Sucesso!',
      venda_id: res.data.venda_id,
      total: res.data.total,
      forma: res.data.forma_pagamento,
      venda: vendaCriada
    }

    limparCarrinho()
    await carregarDados()

    setTimeout(() => {
      notificacaoSucesso.value = null
    }, 6000)
  } catch (err) {
    alert('Erro ao finalizar venda. Verifique a conexão com o servidor.')
  } finally {
    loadingAcao.value = false
  }
}

// Abrir Caixa
const abrirCaixa = async (saldoInicial) => {
  try {
    const res = await axios.post('/api/caixa/abrir', {
      saldo_inicial: Number(saldoInicial)
    })
    if (res.data.erro) {
      alert(res.data.erro)
    } else {
      await carregarDados()
    }
  } catch (err) {
    alert('Erro ao abrir caixa.')
  }
}

// Fecho Cego
const fecharCaixaConfirmado = async (dadosFecho) => {
  try {
    const res = await axios.post('/api/caixa/fecho-cego', dadosFecho)
    isFechoOpen.value = false
    
    if (res.data.erro) {
      alert(res.data.erro)
    } else {
      const aud = res.data.resumo_auditoria
      const msg = aud.quebra_detectada
        ? `🚨 CAIXA FECHADO: Quebra de ${formatKz(aud.diferenca_total)} detetada! Alerta enviado ao WhatsApp do Dono.`
        : `✅ CAIXA FECHADO: Relatório de conferência enviado ao WhatsApp do Dono!`
      alert(msg)
      await carregarDados()
    }
  } catch (err) {
    alert('Erro ao submeter fecho de caixa.')
  }
}

// Abastecimento de Stock
const confirmarAbastecimento = async (dadosStock) => {
  try {
    await axios.post(`/api/produtos/${dadosStock.produto_id}/ajustar-stock`, {
      quantidade: dadosStock.quantidade,
      tipo: 'ENTRADA',
      motivo: dadosStock.motivo
    })
    isStockOpen.value = false
    await carregarDados()
  } catch (err) {
    alert('Erro ao atualizar stock.')
  }
}

// Registar Sangria / Saída de Dinheiro
const confirmarSangria = async (dadosSangria) => {
  try {
    loadingAcao.value = true
    const res = await axios.post('/api/caixa/sangria', dadosSangria)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    isSangriaOpen.value = false
    alert(res.data.mensagem)
    await carregarDados()
  } catch (err) {
    alert('Erro ao registar sangria.')
  } finally {
    loadingAcao.value = false
  }
}

// Cancelar Venda
const confirmarCancelamento = async ({ vendaId, motivo }) => {
  try {
    loadingAcao.value = true
    const res = await axios.post(`/api/vendas/${vendaId}/cancelar`, { motivo })
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    isCancelarOpen.value = false
    alert(res.data.mensagem)
    await carregarDados()
  } catch (err) {
    alert('Erro ao cancelar venda.')
  } finally {
    loadingAcao.value = false
  }
}

// Criar Novo Produto
const salvarProduto = async (dadosProduto) => {
  try {
    loadingAcao.value = true
    const res = await axios.post('/api/produtos', dadosProduto)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    isNovoProdutoOpen.value = false
    alert(res.data.mensagem)
    await carregarDados()
  } catch (err) {
    alert('Erro ao registar produto.')
  } finally {
    loadingAcao.value = false
  }
}

// Criar Nova Categoria
const salvarCategoria = async (dadosCat) => {
  try {
    loadingAcao.value = true
    const res = await axios.post('/api/categorias', dadosCat)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    alert(res.data.mensagem)
    await carregarDados()
  } catch (err) {
    alert('Erro ao registar categoria.')
  } finally {
    loadingAcao.value = false
  }
}

// Handlers de Modais de Vendas
const abrirTalao = (venda) => {
  vendaSelecionada.value = venda
  isReciboOpen.value = true
}

const abrirCancelamento = (venda) => {
  vendaSelecionada.value = venda
  isCancelarOpen.value = true
}
</script>

<template>
  <div class="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
    
    <!-- Navbar Superior -->
    <Navbar 
      :currentTab="currentTab"
      :caixaStatus="caixaStatus"
      :totalItensCarrinho="carrinho.length"
      @change-tab="tab => currentTab = tab"
      @open-fecho="isFechoOpen = true"
      @open-sangria="isSangriaOpen = true"
    />

    <!-- Toast de Notificação de Venda Concluída -->
    <div 
      v-if="notificacaoSucesso" 
      class="fixed bottom-6 right-6 z-50 bg-emerald-500 text-slate-950 p-4 rounded-2xl shadow-2xl flex items-center gap-3 animate-in slide-in-from-bottom"
    >
      <div class="w-10 h-10 rounded-xl bg-slate-950 text-emerald-400 flex items-center justify-center font-black text-lg">
        ✓
      </div>
      <div>
        <h4 class="font-black text-xs uppercase tracking-wider">Venda #{{ notificacaoSucesso.venda_id }} Registada</h4>
        <p class="text-xs font-semibold">
          {{ formatKz(notificacaoSucesso.total) }} pago via {{ notificacaoSucesso.forma }}
        </p>
      </div>
      <button 
        v-if="notificacaoSucesso.venda"
        @click="abrirTalao(notificacaoSucesso.venda)"
        class="ml-2 px-3 py-1.5 bg-slate-950 hover:bg-slate-900 text-emerald-400 text-xs font-bold rounded-lg transition-all"
      >
        🧾 Imprimir Talão
      </button>
    </div>

    <!-- Conteúdo Principal Dinâmico por Aba -->
    <main class="flex-1">
      
      <!-- 1. Balcão / POS -->
      <PosView 
        v-if="currentTab === 'pos'"
        :produtos="produtos"
        :caixaStatus="caixaStatus"
        :carrinho="carrinho"
        @add-to-cart="adicionarAoCarrinho"
        @remove-from-cart="removerDoCarrinho"
        @update-cart-qty="atualizarQtdCarrinho"
        @clear-cart="limparCarrinho"
        @finalizar-venda="finalizarVenda"
        @abrir-modal-stock="isStockOpen = true"
        @abrir-modal-novo-produto="isNovoProdutoOpen = true"
        @abrir-modal-sangria="isSangriaOpen = true"
        @abrir-historico="currentTab = 'vendas'"
        @abrir-caixa="abrirCaixa"
      />

      <!-- 2. Histórico de Vendas & Talões -->
      <HistoricoVendasView 
        v-else-if="currentTab === 'vendas'"
        :vendas="vendas"
        :loading="loadingAcao"
        @atualizar="carregarDados"
        @abrir-talao="abrirTalao"
        @abrir-cancelamento="abrirCancelamento"
      />

      <!-- 3. Dashboard do Dono & Auditoria -->
      <DonoDashboard 
        v-else-if="currentTab === 'dashboard'"
        :resumoDono="resumoDono"
        :loading="loadingAcao"
        @atualizar="carregarDados"
        @abrir-talao="abrirTalao"
        @abrir-cancelamento="abrirCancelamento"
      />

    </main>

    <!-- Modais do Sistema -->
    <FechoCaixaModal 
      :isOpen="isFechoOpen"
      @close="isFechoOpen = false"
      @fechar-caixa-confirmado="fecharCaixaConfirmado"
    />

    <EntradaStockModal 
      :isOpen="isStockOpen"
      :produtos="produtos"
      @close="isStockOpen = false"
      @confirmar-abastecimento="confirmarAbastecimento"
    />

    <ReciboModal 
      :isOpen="isReciboOpen"
      :venda="vendaSelecionada"
      :empresaNome="resumoDono?.empresa || 'KumbuControl - Luanda'"
      :empresaTelefone="resumoDono?.telefone_dono || '+244 923 000 000'"
      @close="isReciboOpen = false"
    />

    <CancelarVendaModal 
      :isOpen="isCancelarOpen"
      :venda="vendaSelecionada"
      :loading="loadingAcao"
      @close="isCancelarOpen = false"
      @confirmar-cancelamento="confirmarCancelamento"
    />

    <SangriaModal 
      :isOpen="isSangriaOpen"
      :loading="loadingAcao"
      @close="isSangriaOpen = false"
      @confirmar-sangria="confirmarSangria"
    />

    <NovoProdutoModal 
      :isOpen="isNovoProdutoOpen"
      :categorias="categorias"
      :loading="loadingAcao"
      @close="isNovoProdutoOpen = false"
      @salvar-produto="salvarProduto"
      @salvar-categoria="salvarCategoria"
    />

  </div>
</template>
