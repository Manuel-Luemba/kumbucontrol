<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  isOpen: Boolean,
  loading: Boolean,
  limiteUsuarios: Number,
  totalUsuarios: Number
})

const emit = defineEmits(['close', 'cadastrar-operador'])

const username = ref('')
const password = ref('')
const firstName = ref('')
const lastName = ref('')
const telefone = ref('')
const erro = ref('')

watch(() => props.isOpen, (newVal) => {
  if (newVal) {
    username.value = ''
    password.value = ''
    firstName.value = ''
    lastName.value = ''
    telefone.value = ''
    erro.value = ''
  }
})

const submeter = () => {
  if (!username.value.trim() || !password.value || !firstName.value.trim()) {
    erro.value = 'Preencha o nome, nome de utilizador e palavra-passe.'
    return
  }
  if (password.value.length < 4) {
    erro.value = 'A palavra-passe deve ter pelo menos 4 caracteres.'
    return
  }

  erro.value = ''
  emit('cadastrar-operador', {
    username: username.value.trim().toLowerCase(),
    password: password.value,
    first_name: firstName.value.trim(),
    last_name: lastName.value.trim(),
    telefone: telefone.value.trim() || null
  })
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
    <div class="relative w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col">
      
      <!-- Cabeçalho -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20 flex items-center justify-center text-lg font-black">
            👤
          </div>
          <div>
            <h3 class="text-sm font-black text-white">Adicionar Novo Operador / Caixa</h3>
            <p class="text-[11px] text-slate-400">Controlo de acessos da sua equipa</p>
          </div>
        </div>
        <button 
          @click="emit('close')"
          class="w-7 h-7 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-xs font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <!-- Barra de Uso do Limite do Plano -->
      <div class="mt-4 p-3 bg-slate-950 border border-slate-800 rounded-xl flex items-center justify-between text-xs">
        <span class="text-slate-400">Caixas em uso no seu plano:</span>
        <span class="font-bold" :class="totalUsuarios >= limiteUsuarios ? 'text-amber-400' : 'text-emerald-400'">
          {{ totalUsuarios }} / {{ limiteUsuarios }} permitidos
        </span>
      </div>

      <!-- Formulário -->
      <form @submit.prevent="submeter" class="mt-4 space-y-3">
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">
              Primeiro Nome <span class="text-rose-400">*</span>
            </label>
            <input 
              type="text" 
              v-model="firstName" 
              placeholder="Ex: Teresa"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500"
              required
            />
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">
              Sobrenome
            </label>
            <input 
              type="text" 
              v-model="lastName" 
              placeholder="Ex: João"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">
            Nome de Utilizador para Login <span class="text-rose-400">*</span>
          </label>
          <input 
            type="text" 
            v-model="username" 
            placeholder="Ex: teresa_caixa"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500"
            required
          />
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">
            Palavra-passe Inicial <span class="text-rose-400">*</span>
          </label>
          <input 
            type="password" 
            v-model="password" 
            placeholder="••••••••"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500"
            required
          />
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">
            Telefone / WhatsApp (Opcional)
          </label>
          <input 
            type="text" 
            v-model="telefone" 
            placeholder="+244 9..."
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500"
          />
        </div>

        <p v-if="erro" class="text-xs text-rose-400 font-semibold">
          {{ erro }}
        </p>

        <!-- Ações -->
        <div class="pt-3 flex gap-3">
          <button 
            type="submit"
            :disabled="loading || totalUsuarios >= limiteUsuarios"
            class="flex-1 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-black rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-lg shadow-blue-600/20 active:scale-95"
          >
            <span>👤</span> {{ loading ? 'A Registar...' : 'Cadastrar Operador' }}
          </button>
          <button 
            type="button"
            @click="emit('close')"
            class="px-5 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs transition-all"
          >
            Cancelar
          </button>
        </div>
      </form>

    </div>
  </div>
</template>
