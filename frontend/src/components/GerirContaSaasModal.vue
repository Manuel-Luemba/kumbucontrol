<script setup>
import { ref, watch } from 'vue'
import axios from 'axios'
import { toast } from '../utils/toast'

const props = defineProps({
  empresa: Object
})

const emit = defineEmits(['close', 'atualizar'])

const aba = ref('dados') // 'dados', 'usuarios', 'perigo'
const loading = ref(false)
const usuarios = ref([])
const loadingUsers = ref(false)

// Form Editar Loja
const form = ref({
  nome_empresa: '',
  telefone_dono: '',
  endereco: '',
  instagram_username: '',
  slug: '',
  plano: 'TESTE',
  max_usuarios: 2,
  valor_mensalidade: 15000
})

// Reset de Senha por Utilizador
const userParaReset = ref(null)
const novaSenhaInput = ref('')
const ultimaSenhaDefinida = ref(null) // { username, senha }

// Eliminar Loja
const confirmacaoNome = ref('')

const carregarUsuarios = async (empId) => {
  try {
    loadingUsers.value = true
    const res = await axios.get(`/api/saas/empresas/${empId}/usuarios`)
    usuarios.value = res.data || []
  } catch (err) {
    toast.error('Erro ao carregar utilizadores desta loja.')
  } finally {
    loadingUsers.value = false
  }
}

watch(() => props.empresa, (emp) => {
  if (emp) {
    aba.value = 'dados'
    userParaReset.value = null
    novaSenhaInput.value = ''
    ultimaSenhaDefinida.value = null
    confirmacaoNome.value = ''
    form.value = {
      nome_empresa: emp.nome || '',
      telefone_dono: emp.telefone_dono || '',
      endereco: emp.endereco || '',
      instagram_username: emp.instagram_username || '',
      slug: emp.slug || '',
      plano: emp.plano || 'TESTE',
      max_usuarios: emp.max_usuarios || 2,
      valor_mensalidade: emp.valor_mensalidade || 15000
    }
    carregarUsuarios(emp.id)
  }
}, { immediate: true })

const salvarDadosLoja = async () => {
  try {
    loading.value = true
    const res = await axios.put(`/api/saas/empresas/${props.empresa.id}`, {
      ...form.value,
      max_usuarios: Number(form.value.max_usuarios || 1),
      valor_mensalidade: Number(form.value.valor_mensalidade || 15000)
    })
    toast.success(res.data?.mensagem || 'Dados da loja atualizados!')
    emit('atualizar')
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao salvar alterações.')
  } finally {
    loading.value = false
  }
}

const gerarSenhaRapida = () => {
  const num = Math.floor(1000 + Math.random() * 9000)
  novaSenhaInput.value = `kumbu${num}`
}

const confirmarResetSenha = async () => {
  if (!userParaReset.value || !novaSenhaInput.value || novaSenhaInput.value.trim().length < 4) {
    toast.warning('A nova palavra-passe deve ter pelo menos 4 caracteres.')
    return
  }
  try {
    loading.value = true
    const senhaFinal = novaSenhaInput.value.trim()
    const res = await axios.post(`/api/saas/usuarios/${userParaReset.value.id}/redefinir-senha`, {
      nova_senha: senhaFinal
    })
    toast.success(res.data?.mensagem || 'Senha redefinida!')
    ultimaSenhaDefinida.value = {
      username: userParaReset.value.username,
      senha: senhaFinal
    }
    userParaReset.value = null
    novaSenhaInput.value = ''
    await carregarUsuarios(props.empresa.id)
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao redefinir senha.')
  } finally {
    loading.value = false
  }
}

const enviarCredenciaisWhatsApp = () => {
  if (!ultimaSenhaDefinida.value || !props.empresa) return
  const tel = (props.empresa.telefone_dono || '').replace(/\D/g, '')
  const telFinal = tel.startsWith('244') ? tel : `244${tel}`
  const msg = `Olá! 👋 Seguem os seus novos dados de acesso ao *KumbuControl* para a loja *${props.empresa.nome}*:\n\n🔗 Link: https://kumbucontrol.vercel.app\n👤 Utilizador: *${ultimaSenhaDefinida.value.username}*\n🔑 Nova Palavra-passe: *${ultimaSenhaDefinida.value.senha}*\n\nQualquer dúvida, estamos à disposição! 🚀`
  window.open(`https://wa.me/${telFinal}?text=${encodeURIComponent(msg)}`, '_blank')
}

const toggleUsuarioAtivo = async (u) => {
  try {
    const res = await axios.post(`/api/saas/usuarios/${u.id}/toggle-ativo`)
    toast.info(res.data?.mensagem || 'Estado do utilizador atualizado.')
    await carregarUsuarios(props.empresa.id)
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao alterar estado do utilizador.')
  }
}

const eliminarLoja = async () => {
  if (confirmacaoNome.value.trim().toLowerCase() !== props.empresa.nome.trim().toLowerCase()) {
    toast.warning('Digite exatamente o nome da loja para confirmar a eliminação.')
    return
  }
  try {
    loading.value = true
    const res = await axios.delete(`/api/saas/empresas/${props.empresa.id}`)
    toast.success(res.data?.mensagem || 'Loja eliminada.')
    emit('atualizar')
    emit('close')
  } catch (err) {
    toast.error(err.response?.data?.erro || 'Erro ao eliminar loja.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div v-if="empresa" class="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
    <div class="bg-slate-900 border border-slate-800 w-full max-w-2xl rounded-3xl p-6 shadow-2xl space-y-5 my-6">
      
      <!-- Topo -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div>
          <span class="text-[10px] font-black uppercase tracking-wider text-purple-400">Gestão Completa de Conta SaaS</span>
          <h3 class="text-base font-black text-white">#{{ empresa.id }} {{ empresa.nome }}</h3>
        </div>
        <button @click="emit('close')" class="w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold text-xs">✕</button>
      </div>

      <!-- Abas -->
      <div class="flex items-center gap-1.5 bg-slate-950 p-1 rounded-xl border border-slate-800">
        <button
          type="button"
          @click="aba = 'dados'"
          class="flex-1 py-2 rounded-lg text-xs font-bold transition-all"
          :class="aba === 'dados' ? 'bg-purple-600 text-white' : 'text-slate-400 hover:text-white'"
        >
          ✏️ Dados & Limites
        </button>
        <button
          type="button"
          @click="aba = 'usuarios'"
          class="flex-1 py-2 rounded-lg text-xs font-bold transition-all"
          :class="aba === 'usuarios' ? 'bg-emerald-500 text-slate-950 font-black' : 'text-slate-400 hover:text-white'"
        >
          🔑 Utilizadores & Senhas ({{ usuarios.length }})
        </button>
        <button
          v-if="empresa.id !== 1"
          type="button"
          @click="aba = 'perigo'"
          class="px-3.5 py-2 rounded-lg text-xs font-bold transition-all"
          :class="aba === 'perigo' ? 'bg-rose-600 text-white' : 'text-rose-400 hover:text-rose-300'"
        >
          🗑️ Eliminar
        </button>
      </div>

      <!-- ABA 1: EDITAR DADOS & LIMITES -->
      <div v-if="aba === 'dados'" class="space-y-3.5 text-xs">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block font-bold text-slate-400 mb-1">Nome da Loja</label>
            <input v-model="form.nome_empresa" type="text" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white font-semibold focus:outline-none focus:border-purple-500" />
          </div>
          <div>
            <label class="block font-bold text-slate-400 mb-1">WhatsApp do Dono</label>
            <input v-model="form.telefone_dono" type="text" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-purple-500" />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block font-bold text-slate-400 mb-1">Endereço / Bairro</label>
            <input v-model="form.endereco" type="text" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-purple-500" />
          </div>
          <div>
            <label class="block font-bold text-pink-300 mb-1">📸 Instagram (@da_loja)</label>
            <input v-model="form.instagram_username" type="text" placeholder="ex: jacishop_ao" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-pink-500" />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label class="block font-bold text-slate-400 mb-1">Plano</label>
            <select v-model="form.plano" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-white font-bold focus:outline-none">
              <option value="TESTE">Teste Gratuito</option>
              <option value="BASICO">Plano Básico (1 Caixa)</option>
              <option value="PRO">Plano Pro (até 3 Caixas)</option>
              <option value="ILIMITADO">Plano Ilimitado</option>
            </select>
          </div>
          <div>
            <label class="block font-bold text-slate-400 mb-1">Limite de Caixas</label>
            <input v-model="form.max_usuarios" type="number" min="1" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-white font-bold focus:outline-none" />
          </div>
          <div>
            <label class="block font-bold text-slate-400 mb-1">Mensalidade (Kz)</label>
            <input v-model="form.valor_mensalidade" type="number" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-emerald-400 font-black focus:outline-none" />
          </div>
        </div>

        <div>
          <label class="block font-bold text-slate-400 mb-1">Link do Catálogo Online (slug)</label>
          <div class="flex items-center bg-slate-950 border border-slate-800 rounded-xl px-3 py-2">
            <span class="text-slate-500 text-[11px] font-mono">.../loja/</span>
            <input v-model="form.slug" type="text" class="flex-1 bg-transparent text-teal-400 font-mono font-bold text-xs focus:outline-none ml-0.5" />
          </div>
        </div>

        <div class="pt-2 flex justify-end">
          <button @click="salvarDadosLoja" :disabled="loading" class="px-6 py-2.5 bg-purple-600 hover:bg-purple-500 text-white font-black rounded-xl text-xs shadow-lg active:scale-95 transition-all">
            {{ loading ? 'A Gravar...' : '💾 Guardar Alterações da Loja' }}
          </button>
        </div>
      </div>

      <!-- ABA 2: UTILIZADORES & RESET DE SENHAS -->
      <div v-if="aba === 'usuarios'" class="space-y-4">
        <!-- Banner de envio rápido no WhatsApp após reset -->
        <div v-if="ultimaSenhaDefinida" class="p-3.5 bg-emerald-500/10 border border-emerald-500/30 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="text-xs text-emerald-200">
            <div class="font-black text-emerald-400">✓ Nova senha gravada para @{{ ultimaSenhaDefinida.username }}</div>
            <div class="font-mono text-[11px] mt-0.5">Senha: <strong>{{ ultimaSenhaDefinida.senha }}</strong></div>
          </div>
          <button @click="enviarCredenciaisWhatsApp" class="px-3.5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black rounded-xl text-xs shrink-0 active:scale-95">
            💬 Enviar no WhatsApp
          </button>
        </div>

        <div v-if="loadingUsers" class="py-8 text-center text-xs text-slate-500">A carregar utilizadores...</div>

        <div v-else class="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
          <div
            v-for="u in usuarios"
            :key="u.id"
            class="bg-slate-950 border border-slate-800 rounded-2xl p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          >
            <div>
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-black text-xs text-white">{{ u.nome }}</span>
                <span class="text-[11px] font-mono text-emerald-400">@{{ u.username }}</span>
                <span
                  class="text-[9px] uppercase font-black px-2 py-0.5 rounded-full"
                  :class="u.cargo === 'DONO' ? 'bg-purple-500/20 text-purple-300' : 'bg-blue-500/20 text-blue-300'"
                >
                  {{ u.cargo }}
                </span>
                <span v-if="!u.ativo" class="text-[9px] uppercase font-black px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-400">
                  Bloqueado
                </span>
              </div>
              <div class="text-[10px] text-slate-500 mt-0.5">
                👀 Último acesso: {{ u.ultimo_acesso }}
                <span v-if="u.sessao_ativa" class="ml-2 text-emerald-400">• Sessão única ativa</span>
              </div>
            </div>

            <div class="flex items-center gap-1.5 shrink-0">
              <button
                @click="userParaReset = u; novaSenhaInput = ''"
                class="px-3 py-1.5 bg-amber-500/15 hover:bg-amber-500 text-amber-300 hover:text-slate-950 border border-amber-500/30 rounded-xl text-[11px] font-bold transition-all"
              >
                🔑 Reset Senha
              </button>
              <button
                @click="toggleUsuarioAtivo(u)"
                class="px-2.5 py-1.5 rounded-xl text-[11px] font-bold border transition-all"
                :class="u.ativo ? 'bg-rose-500/10 text-rose-400 border-rose-500/20 hover:bg-rose-500 hover:text-white' : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20 hover:bg-emerald-500 hover:text-slate-950'"
              >
                {{ u.ativo ? '🔒' : '🔓' }}
              </button>
            </div>
          </div>
        </div>

        <!-- Caixa Inline de Redefinição de Senha -->
        <div v-if="userParaReset" class="bg-slate-950 border border-amber-500/40 rounded-2xl p-4 space-y-3">
          <div class="flex items-center justify-between">
            <span class="text-xs font-black text-amber-400">🔑 Nova Palavra-Passe para @{{ userParaReset.username }}</span>
            <button @click="userParaReset = null" class="text-xs text-slate-400 hover:text-white">Cancelar</button>
          </div>
          <div class="flex gap-2">
            <input
              v-model="novaSenhaInput"
              type="text"
              placeholder="Digite a nova senha (mín. 4 caracteres)"
              class="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-amber-500"
            />
            <button type="button" @click="gerarSenhaRapida" class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-[11px] font-bold">
              🎲 Gerar
            </button>
            <button @click="confirmarResetSenha" :disabled="loading" class="px-4 py-2 bg-amber-500 hover:bg-amber-400 text-slate-950 rounded-xl text-xs font-black">
              Salvar
            </button>
          </div>
        </div>
      </div>

      <!-- ABA 3: ZONA DE PERIGO -->
      <div v-if="aba === 'perigo'" class="bg-rose-950/30 border border-rose-500/30 rounded-2xl p-5 space-y-3 text-xs">
        <h4 class="text-sm font-black text-rose-400">⚠️ Eliminar Loja Permanentemente</h4>
        <p class="text-slate-300 leading-relaxed">
          Esta ação apaga a loja <strong>{{ empresa.nome }}</strong>, todos os seus produtos, vendas e utilizadores. Use apenas para limpar lojas de teste ou demonstração.
        </p>
        <div>
          <label class="block text-[11px] font-bold text-slate-400 mb-1">
            Para confirmar, digite exatamente: <strong class="text-white">{{ empresa.nome }}</strong>
          </label>
          <input v-model="confirmacaoNome" type="text" :placeholder="empresa.nome" class="w-full bg-slate-950 border border-rose-500/40 rounded-xl px-3.5 py-2.5 text-white focus:outline-none" />
        </div>
        <button @click="eliminarLoja" :disabled="loading" class="px-5 py-2.5 bg-rose-600 hover:bg-rose-500 text-white font-black rounded-xl text-xs">
          🗑️ Confirmar Eliminação Permanente
        </button>
      </div>

    </div>
  </div>
</template>
