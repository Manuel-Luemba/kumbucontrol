<script setup>
import { ref, watch, onMounted } from 'vue'
import axios from 'axios'

import Navbar from './components/Navbar.vue'
import LoginView from './components/LoginView.vue'
import PosView from './components/PosView.vue'
import HistoricoVendasView from './components/HistoricoVendasView.vue'
import DonoDashboard from './components/DonoDashboard.vue'
import FechoCaixaModal from './components/FechoCaixaModal.vue'
import EntradaStockModal from './components/EntradaStockModal.vue'
import ReciboModal from './components/ReciboModal.vue'
import CancelarVendaModal from './components/CancelarVendaModal.vue'
import SangriaModal from './components/SangriaModal.vue'
import NovoProdutoModal from './components/NovoProdutoModal.vue'
import EditarProdutoModal from './components/EditarProdutoModal.vue'
import NovoOperadorModal from './components/NovoOperadorModal.vue'
import SaasAdminView from './components/SaasAdminView.vue'
import NovaEmpresaModal from './components/NovaEmpresaModal.vue'
import ToastContainer from './components/ToastContainer.vue'
import CatalogoPublicoView from './components/CatalogoPublicoView.vue'
import ContaExpiradaView from './components/ContaExpiradaView.vue'
import { tocarSomSucessoVenda, tocarSomErro } from './utils/audio'
import { toast } from './utils/toast'

// Detetar se é o link público de Catálogo Online (/loja/<slug> ou ?loja=<slug>)
const detetarSlugCatalogo = () => {
  if (typeof window === 'undefined') return null
  const matchPath = window.location.pathname.match(/^\/loja\/([^/]+)\/?$/i)
  if (matchPath && matchPath[1]) return decodeURIComponent(matchPath[1])
  const params = new URLSearchParams(window.location.search)
  return params.get('loja') || null
}
const catalogoPublicoSlug = ref(detetarSlugCatalogo())

// Estado de Conta Expirada / Suspensa e Rede Offline
const contaBloqueadaInfo = ref(null)
const periodoDashboard = ref('hoje')
const semInternet = ref(typeof navigator !== 'undefined' ? !navigator.onLine : false)

// Sessão do Utilizador
const usuarioLogado = ref(null)

const currentTab = ref('pos') // 'pos', 'vendas', 'dashboard'
const produtos = ref([])
const categorias = ref([])
const vendas = ref([])
const equipa = ref([])
const caixaStatus = ref(null) // null enquanto carrega da API para não piscar
const resumoDono = ref(null)
const carregandoInicial = ref(true)
const carrinho = ref([])

// Modais
const isFechoOpen = ref(false)
const isStockOpen = ref(false)
const isReciboOpen = ref(false)
const isCancelarOpen = ref(false)
const isSangriaOpen = ref(false)
const isNovoProdutoOpen = ref(false)
const isEditarProdutoOpen = ref(false)
const produtoParaEditar = ref(null)
const isNovoOperadorOpen = ref(false)
const empresasSaas = ref([])
const isNovaEmpresaOpen = ref(false)

const vendaSelecionada = ref(null)
const notificacaoSucesso = ref(null)
const loadingAcao = ref(false)

const formatKz = (val) => {
  return Number(val || 0).toLocaleString('pt-AO') + ' Kz'
}

// Inicializar Sessão
const inicializarSessao = () => {
  const userJson = localStorage.getItem('kumbu_user')
  const token = localStorage.getItem('kumbu_token')
  if (userJson && token) {
    try {
      usuarioLogado.value = JSON.parse(userJson)
    } catch (e) {
      usuarioLogado.value = null
    }
  } else {
    usuarioLogado.value = null
  }
}

// Carregar Dados da Empresa do Utilizador Autenticado
const carregarDados = async (tentativas = 3) => {
  if (!usuarioLogado.value) return

  try {
    carregandoInicial.value = true
    const chamadas = [
      axios.get('/api/produtos'),
      axios.get('/api/categorias'),
      axios.get('/api/caixa/atual'),
      axios.get('/api/vendas?limite=100')
    ]

    // Se for DONO, também carrega resumo financeiro e lista da equipa
    if (usuarioLogado.value.cargo === 'DONO') {
      chamadas.push(axios.get(`/api/dashboard/resumo?periodo=${periodoDashboard.value}`))
      chamadas.push(axios.get('/api/equipa'))
    }

    const [resProds, resCats, resCaixa, resVendas, resDono, resEquipa] = await Promise.all(chamadas)
    
    produtos.value = resProds.data
    categorias.value = resCats.data
    caixaStatus.value = resCaixa.data
    vendas.value = resVendas.data

    if (resDono) resumoDono.value = resDono.data
    if (resEquipa) equipa.value = resEquipa.data

    // Se for SuperAdmin, carrega também as lojas para o painel SaaS
    if (usuarioLogado.value.is_superuser) {
      carregarEmpresasSaas()
    }

  } catch (err) {
    console.error('Erro ao conectar com KumbuControl API:', err)
    if (tentativas > 1) {
      setTimeout(() => carregarDados(tentativas - 1), 1500)
    }
  } finally {
    carregandoInicial.value = false
  }
}

const mudarPeriodoDashboard = async (novoPeriodo) => {
  periodoDashboard.value = novoPeriodo
  try {
    loadingAcao.value = true
    const res = await axios.get(`/api/dashboard/resumo?periodo=${novoPeriodo}`)
    resumoDono.value = res.data
  } catch (err) {
    toast.error('Erro ao carregar relatório deste período.')
  } finally {
    loadingAcao.value = false
  }
}

onMounted(() => {
  // Monitorar ligação à internet para proteger o balcão
  window.addEventListener('online', () => {
    semInternet.value = false
    toast.success('Ligação à internet restabelecida!')
  })
  window.addEventListener('offline', () => {
    semInternet.value = true
    toast.warning('Sem ligação à internet. O carrinho atual foi guardado em segurança!', 6000)
  })

  // Restaurar carrinho salvo caso a página tenha recarregado durante queda de rede
  try {
    const savedCart = localStorage.getItem('kumbu_cart_backup')
    if (savedCart) {
      const parsed = JSON.parse(savedCart)
      if (Array.isArray(parsed) && parsed.length > 0) carrinho.value = parsed
    }
  } catch (e) {}

  if (catalogoPublicoSlug.value) return
  inicializarSessao()
  if (usuarioLogado.value) {
    carregarDados()
  }

  window.addEventListener('kumbu_auth_expired', () => {
    usuarioLogado.value = null
    const motivo = sessionStorage.getItem('kumbu_logout_reason')
    if (motivo) {
      toast.warning(motivo, 8000)
      sessionStorage.removeItem('kumbu_logout_reason')
    }
  })
})

watch(carrinho, (novo) => {
  try {
    if (novo && novo.length > 0) {
      localStorage.setItem('kumbu_cart_backup', JSON.stringify(novo))
    } else {
      localStorage.removeItem('kumbu_cart_backup')
    }
  } catch (e) {}
}, { deep: true })

const emModoSuporte = ref(Boolean(localStorage.getItem('kumbu_admin_backup_token')))

const entrarComoLoja = async (empresaId) => {
  try {
    loadingAcao.value = true
    const res = await axios.post(`/api/saas/empresas/${empresaId}/impersonate`)
    if (res.data?.token && res.data?.usuario) {
      // Guardar sessão original do SuperAdmin
      if (!localStorage.getItem('kumbu_admin_backup_token')) {
        localStorage.setItem('kumbu_admin_backup_token', localStorage.getItem('kumbu_token') || '')
        localStorage.setItem('kumbu_admin_backup_user', localStorage.getItem('kumbu_user') || '')
      }
      localStorage.setItem('kumbu_token', res.data.token)
      localStorage.setItem('kumbu_user', JSON.stringify(res.data.usuario))
      usuarioLogado.value = res.data.usuario
      emModoSuporte.value = true
      currentTab.value = 'dashboard'
      toast.info(`Modo Suporte ativo: a gerir '${res.data.usuario.empresa_nome}' sem alterar a senha do cliente.`)
      await carregarDados()
    }
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao iniciar Modo Suporte.')
  } finally {
    loadingAcao.value = false
  }
}

const sairModoSuporte = async () => {
  const backupToken = localStorage.getItem('kumbu_admin_backup_token')
  const backupUser = localStorage.getItem('kumbu_admin_backup_user')
  if (backupToken && backupUser) {
    localStorage.setItem('kumbu_token', backupToken)
    localStorage.setItem('kumbu_user', backupUser)
    localStorage.removeItem('kumbu_admin_backup_token')
    localStorage.removeItem('kumbu_admin_backup_user')
    emModoSuporte.value = false
    usuarioLogado.value = JSON.parse(backupUser)
    currentTab.value = 'saas'
    toast.success('Voltou para o Painel SuperAdmin!')
    await carregarDados()
  }
}

const onLoginSucesso = (usuario) => {
  usuarioLogado.value = usuario
  currentTab.value = 'pos'
  carregarDados()
}

const fazerLogout = () => {
  localStorage.removeItem('kumbu_token')
  localStorage.removeItem('kumbu_user')
  usuarioLogado.value = null
  produtos.value = []
  carrinho.value = []
  vendas.value = []
}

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
  if (carrinho.value && carrinho.value.length > 0) {
    carrinho.value.splice(0, carrinho.value.length)
  }
  carrinho.value = []
}

// Finalizar Venda Atómica com Suporte a Pagamento Misto e Troco
const finalizarVenda = async (dadosOuForma) => {
  try {
    loadingAcao.value = true
    const itens = carrinho.value.map(i => ({
      produto_id: i.produto.id,
      quantidade: i.quantidade
    }))

    const payload = typeof dadosOuForma === 'object' ? {
      forma_pagamento: dadosOuForma.forma_pagamento,
      desconto: dadosOuForma.desconto || 0,
      valor_dinheiro: dadosOuForma.valor_dinheiro,
      valor_tpa: dadosOuForma.valor_tpa,
      valor_entregue: dadosOuForma.valor_entregue,
      troco: dadosOuForma.troco,
      canal_venda: dadosOuForma.canal_venda || 'BALCAO',
      tipo_entrega: dadosOuForma.tipo_entrega || 'BALCAO',
      taxa_entrega: dadosOuForma.taxa_entrega || 0,
      endereco_entrega: dadosOuForma.endereco_entrega || null,
      itens
    } : {
      forma_pagamento: dadosOuForma,
      itens
    }

    const res = await axios.post('/api/vendas', payload)

    if (res.data.erro) {
      tocarSomErro()
      toast.error(res.data.erro)
      return
    }

    // 1. Limpar imediatamente o carrinho da venda anterior
    limparCarrinho()
    tocarSomSucessoVenda()

    const vendaCriada = res.data.venda

    notificacaoSucesso.value = {
      titulo: 'Venda Concluída com Sucesso!',
      venda_id: res.data.venda_id,
      total: res.data.total,
      forma: res.data.forma_pagamento,
      venda: vendaCriada
    }

    // 2. Abrir o talão / recibo na hora para impressão ou conferência
    if (vendaCriada) {
      abrirTalao(vendaCriada)
    }

    await carregarDados()

    setTimeout(() => {
      notificacaoSucesso.value = null
    }, 6000)
  } catch (err) {
    toast.error('Erro ao finalizar venda. Verifique a conexão com o servidor.')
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
      toast.error(res.data.erro)
    } else {
      toast.success('Caixa aberto com sucesso! Bom turno de vendas.')
      await carregarDados()
    }
  } catch (err) {
    toast.error('Erro ao abrir caixa.')
  }
}

// Fecho Cego
const fecharCaixaConfirmado = async (dadosFecho) => {
  try {
    const res = await axios.post('/api/caixa/fecho-cego', dadosFecho)
    isFechoOpen.value = false
    
    if (res.data.erro) {
      toast.error(res.data.erro)
    } else {
      const aud = res.data.resumo_auditoria
      if (aud.quebra_detectada) {
        toast.warning(`CAIXA FECHADO: Quebra de ${formatKz(aud.diferenca_total)} detetada! Alerta enviado ao Dono.`, 7000)
      } else {
        toast.success('CAIXA FECHADO: Relatório de conferência enviado ao WhatsApp do Dono!', 6000)
      }
      await carregarDados()
    }
  } catch (err) {
    toast.error('Erro ao submeter fecho de caixa.')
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
    toast.success('Stock atualizado com sucesso!')
    await carregarDados()
  } catch (err) {
    toast.error('Erro ao atualizar stock.')
  }
}

// Registar Sangria
const confirmarSangria = async (dadosSangria) => {
  try {
    loadingAcao.value = true
    const res = await axios.post('/api/caixa/sangria', dadosSangria)
    if (res.data.erro) {
      toast.error(res.data.erro)
      return
    }
    isSangriaOpen.value = false
    toast.success(res.data.mensagem)
    await carregarDados()
  } catch (err) {
    toast.error('Erro ao registar saída de caixa.')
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

// Cadastrar Novo Operador (com validação de limite)
const cadastrarNovoOperador = async (dadosOp) => {
  try {
    loadingAcao.value = true
    const res = await axios.post('/api/equipa', dadosOp)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    isNovoOperadorOpen.value = false
    alert(res.data.mensagem)
    await carregarDados()
  } catch (err) {
    const msg = err.response?.data?.erro || 'Erro ao cadastrar operador.'
    alert(msg)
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

// Editar Produto (Dono)
const abrirModalEditarProduto = (prod) => {
  produtoParaEditar.value = prod
  isEditarProdutoOpen.value = true
}

const salvarEdicaoProduto = async (produtoId, dados) => {
  try {
    loadingAcao.value = true
    const res = await axios.put(`/api/produtos/${produtoId}`, dados)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    isEditarProdutoOpen.value = false
    alert(res.data.mensagem || 'Artigo atualizado!')
    await carregarDados()
  } catch (err) {
    const msg = err.response?.data?.erro || 'Erro ao atualizar artigo.'
    alert(msg)
  } finally {
    loadingAcao.value = false
  }
}

// Gestão SaaS Master (Apenas SuperAdmin / Manuel)
const carregarEmpresasSaas = async () => {
  if (!usuarioLogado.value?.is_superuser) return
  try {
    const res = await axios.get('/api/saas/empresas')
    empresasSaas.value = res.data
  } catch (err) {
    console.error('Erro ao carregar empresas SaaS:', err)
  }
}

const cadastrarNovaEmpresa = async (dadosEmpresa) => {
  try {
    loadingAcao.value = true
    const res = await axios.post('/api/saas/empresas', dadosEmpresa)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    isNovaEmpresaOpen.value = false
    alert(res.data.mensagem)
    await carregarEmpresasSaas()
  } catch (err) {
    let msg = err.response?.data?.erro
    if (!msg && err.response?.data?.detail) {
      if (Array.isArray(err.response.data.detail)) {
        msg = err.response.data.detail.map(d => `${d.loc?.join('.') || 'Campo'}: ${d.msg}`).join('\n')
      } else {
        msg = err.response.data.detail
      }
    }
    if (!msg) {
      msg = err.response?.data?.message || err.message || 'Erro ao cadastrar empresa.'
    }
    alert(msg)
  } finally {
    loadingAcao.value = false
  }
}

const toggleStatusEmpresa = async (empresaId) => {
  try {
    loadingAcao.value = true
    const res = await axios.post(`/api/saas/empresas/${empresaId}/toggle-status`)
    if (res.data.erro) {
      alert(res.data.erro)
      return
    }
    alert(res.data.mensagem)
    await carregarEmpresasSaas()
  } catch (err) {
    alert('Erro ao alterar status da empresa.')
  } finally {
    loadingAcao.value = false
  }
}

const estenderTesteEmpresa = async (empresaId, dias) => {
  try {
    loadingAcao.value = true
    const res = await axios.put(`/api/saas/empresas/${empresaId}`, {
      dias_teste: dias
    })
    toast.success(res.data.mensagem || `Prazo de teste atualizado para ${dias} dias com sucesso!`)
    await carregarEmpresasSaas()
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao alterar prazo de teste.')
  } finally {
    loadingAcao.value = false
  }
}
</script>

<template>
  <!-- Notificações Toast Globais -->
  <ToastContainer />

  <!-- CATÁLOGO ONLINE PÚBLICO (/loja/<slug>) — SEM LOGIN -->
  <CatalogoPublicoView v-if="catalogoPublicoSlug" :slug="catalogoPublicoSlug" />

  <!-- TELA DE CONTA EXPIRADA / SUSPENSA -->
  <ContaExpiradaView
    v-else-if="contaBloqueadaInfo"
    :empresaNome="contaBloqueadaInfo.empresaNome"
    :mensagem="contaBloqueadaInfo.mensagem"
    :codigo="contaBloqueadaInfo.codigo"
    @voltar-login="contaBloqueadaInfo = null"
  />

  <!-- ECRÃ DE LOGIN OBRIGATÓRIO SE NÃO ESTIVER AUTENTICADO -->
  <LoginView
    v-else-if="!usuarioLogado"
    @login-sucesso="onLoginSucesso"
    @conta-bloqueada="info => contaBloqueadaInfo = info"
  />

  <!-- APLICAÇÃO PRINCIPAL (SE ESTIVER AUTENTICADO) -->
  <div v-else class="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">

    <!-- Aviso de Queda de Internet -->
    <div
      v-if="semInternet"
      class="bg-amber-500 text-slate-950 px-4 py-1.5 text-center text-xs font-black flex items-center justify-center gap-2 z-50"
    >
      <span>📶</span> Sem ligação à internet — o teu carrinho está protegido localmente. Aguarda a rede voltar para concluir a venda.
    </div>

    <!-- Barra Fixa de Modo Suporte (Quando SuperAdmin está a aceder à conta de uma loja cliente) -->
    <div
      v-if="emModoSuporte"
      class="bg-gradient-to-r from-indigo-700 via-purple-700 to-indigo-700 text-white px-4 py-2 text-xs font-bold flex flex-wrap items-center justify-between gap-2 shadow-lg z-50"
    >
      <div class="flex items-center gap-2">
        <span>👁️</span>
        <span>MODO SUPORTE SUPERADMIN — A visualizar e gerir a loja: <strong class="underline">{{ usuarioLogado?.empresa_nome }}</strong></span>
      </div>
      <button
        @click="sairModoSuporte"
        class="px-3.5 py-1 bg-white text-indigo-950 hover:bg-slate-100 font-black rounded-lg text-[11px] transition-all active:scale-95"
      >
        ← Voltar ao SuperAdmin
      </button>
    </div>
    
    <!-- Navbar Superior -->
    <Navbar 
      :currentTab="currentTab"
      :caixaStatus="caixaStatus"
      :usuarioLogado="usuarioLogado"
      :totalItensCarrinho="carrinho.length"
      @change-tab="tab => currentTab = tab"
      @open-fecho="isFechoOpen = true"
      @open-sangria="isSangriaOpen = true"
      @logout="fazerLogout"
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
      
      <!-- Indicador de Carregamento Inicial -->
      <div v-if="carregandoInicial && !caixaStatus" class="flex flex-col items-center justify-center py-24 text-slate-500">
        <div class="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mb-3"></div>
        <p class="text-xs font-semibold">A carregar dados da loja...</p>
      </div>

      <!-- 1. Balcão / POS -->
      <PosView 
        v-else-if="currentTab === 'pos'"
        :produtos="produtos"
        :caixaStatus="caixaStatus"
        :carrinho="carrinho"
        :isDono="usuarioLogado?.cargo === 'DONO'"
        @add-to-cart="adicionarAoCarrinho"
        @remove-from-cart="removerDoCarrinho"
        @update-cart-qty="atualizarQtdCarrinho"
        @clear-cart="limparCarrinho"
        @finalizar-venda="finalizarVenda"
        @abrir-modal-stock="isStockOpen = true"
        @abrir-modal-novo-produto="isNovoProdutoOpen = true"
        @abrir-modal-editar-produto="abrirModalEditarProduto"
        @abrir-modal-sangria="isSangriaOpen = true"
        @abrir-historico="currentTab = 'vendas'"
        @abrir-caixa="abrirCaixa"
      />

      <!-- 2. Histórico de Vendas & Talões -->
      <HistoricoVendasView 
        v-else-if="currentTab === 'vendas'"
        :vendas="vendas"
        :caixaStatus="caixaStatus"
        :isDono="usuarioLogado?.cargo === 'DONO'"
        :loading="loadingAcao"
        @atualizar="carregarDados"
        @abrir-talao="abrirTalao"
        @abrir-cancelamento="abrirCancelamento"
      />

      <!-- 3. Dashboard do Dono & Auditoria (Apenas se for DONO) -->
      <DonoDashboard 
        v-else-if="currentTab === 'dashboard' && usuarioLogado.cargo === 'DONO'"
        :resumoDono="resumoDono"
        :equipa="equipa"
        :loading="loadingAcao"
        :periodoAtivo="periodoDashboard"
        @atualizar="carregarDados"
        @mudar-periodo="mudarPeriodoDashboard"
        @abrir-talao="abrirTalao"
        @abrir-cancelamento="abrirCancelamento"
        @abrir-modal-operador="isNovoOperadorOpen = true"
      />

      <!-- 4. Painel SuperAdmin SaaS (Apenas para o Manuel / SuperAdmin da Plataforma) -->
      <SaasAdminView 
        v-else-if="currentTab === 'saas' && usuarioLogado.is_superuser"
        :empresas="empresasSaas"
        :loading="loadingAcao"
        @atualizar="carregarEmpresasSaas"
        @abrir-modal-nova-empresa="isNovaEmpresaOpen = true"
        @toggle-status-empresa="toggleStatusEmpresa"
        @estender-teste="estenderTesteEmpresa"
        @entrar-como-loja="entrarComoLoja"
      />

    </main>

    <!-- Modais do Sistema -->
    <NovaEmpresaModal 
      :isOpen="isNovaEmpresaOpen"
      :loading="loadingAcao"
      @close="isNovaEmpresaOpen = false"
      @cadastrar-empresa="cadastrarNovaEmpresa"
    />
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
      :empresaNome="usuarioLogado?.empresa_nome || 'KumbuControl - Luanda'"
      :empresaTelefone="usuarioLogado?.telefone_dono || '+244 923 000 000'"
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

    <EditarProdutoModal 
      :isOpen="isEditarProdutoOpen"
      :produto="produtoParaEditar"
      :categorias="categorias"
      :loading="loadingAcao"
      @close="isEditarProdutoOpen = false"
      @salvar-edicao="salvarEdicaoProduto"
    />

    <NovoOperadorModal 
      :isOpen="isNovoOperadorOpen"
      :loading="loadingAcao"
      :limiteUsuarios="usuarioLogado?.max_usuarios || 2"
      :totalUsuarios="usuarioLogado?.total_usuarios || 1"
      @close="isNovoOperadorOpen = false"
      @cadastrar-operador="cadastrarNovoOperador"
    />

  </div>
</template>
