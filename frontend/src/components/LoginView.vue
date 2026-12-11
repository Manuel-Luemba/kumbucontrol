<script setup>
import { ref } from 'vue'
import axios from 'axios'

const emit = defineEmits(['login-sucesso', 'conta-bloqueada'])

const username = ref('')
const password = ref('')
const erro = ref('')
const loading = ref(false)

const fazerLogin = async () => {
  if (!username.value.trim() || !password.value) {
    erro.value = 'Por favor, informe o utilizador e a palavra-passe.'
    return
  }

  try {
    loading.value = true
    erro.value = ''
    
    const res = await axios.post('/api/auth/login', {
      username: username.value.trim(),
      password: password.value
    })

    const { token, usuario } = res.data
    localStorage.setItem('kumbu_token', token)
    localStorage.setItem('kumbu_user', JSON.stringify(usuario))
    
    emit('login-sucesso', usuario)
  } catch (err) {
    if (err.response && err.response.data && (err.response.data.codigo === 'CONTA_EXPIRADA' || err.response.data.codigo === 'CONTA_SUSPENSA')) {
      emit('conta-bloqueada', {
        codigo: err.response.data.codigo,
        empresaNome: err.response.data.empresa_nome,
        mensagem: err.response.data.erro
      })
      return
    }
    if (err.response && err.response.data && err.response.data.erro) {
      erro.value = err.response.data.erro
    } else {
      erro.value = 'Falha ao autenticar. Verifique a sua conexão com a internet.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-slate-950 flex flex-col justify-center items-center p-4">
    <div class="w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-8 shadow-2xl relative overflow-hidden">
      
      <!-- Detalhe decorativo no topo -->
      <div class="absolute -top-12 -right-12 w-32 h-32 bg-emerald-500/10 rounded-full blur-2xl pointer-events-none"></div>

      <!-- Logotipo KumbuControl -->
      <div class="text-center mb-8">
        <div class="w-14 h-14 rounded-2xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center font-black text-3xl text-slate-950 shadow-xl shadow-emerald-500/20 mx-auto mb-3">
          K
        </div>
        <div class="flex items-center justify-center gap-2">
          <h1 class="text-2xl font-black tracking-tight text-white">KumbuControl</h1>
          <span class="text-[10px] uppercase font-black px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            AO
          </span>
        </div>
        <p class="text-xs text-slate-400 mt-1">
          Sistema Anti-Roubo, Gestão de Caixa & Stock para Angola
        </p>
      </div>

      <!-- Formulário de Login -->
      <form @submit.prevent="fazerLogin" class="space-y-4">
        <div>
          <label class="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-1.5">
            Nome de Utilizador
          </label>
          <input 
            type="text" 
            v-model="username"
            placeholder="Ex: manuel ou operador_caixa"
            autocomplete="username"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 transition-colors"
            required
          />
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-1.5">
            Palavra-passe
          </label>
          <input 
            type="password" 
            v-model="password"
            placeholder="••••••••"
            autocomplete="current-password"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 transition-colors"
            required
          />
        </div>

        <!-- Mensagem de Erro -->
        <div v-if="erro" class="p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl text-xs text-rose-400 font-semibold flex items-center gap-2">
          <span>⚠️</span> {{ erro }}
        </div>

        <!-- Botão Entrar -->
        <button 
          type="submit"
          :disabled="loading"
          class="w-full py-3.5 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-black rounded-xl text-sm transition-all flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/20 active:scale-98 mt-2"
        >
          <span v-if="loading" class="animate-spin text-base">⏳</span>
          <span>{{ loading ? 'A Autenticar...' : 'Entrar no Sistema' }}</span>
        </button>
      </form>

      <!-- Rodapé informativo -->
      <div class="mt-8 pt-4 border-t border-slate-800/80 text-center text-[11px] text-slate-500 space-y-1">
        <p>Acesso exclusivo para empresas e operadores autorizados.</p>
        <p class="text-[10px] text-slate-600">Para cadastrar a sua loja no KumbuControl, contacte o suporte.</p>
      </div>

    </div>
  </div>
</template>
