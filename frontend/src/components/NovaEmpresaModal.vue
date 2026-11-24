<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  isOpen: Boolean,
  loading: Boolean
})

const emit = defineEmits(['close', 'cadastrar-empresa'])

const nomeEmpresa = ref('')
const nomeDono = ref('')
const telefoneDono = ref('+244 ')
const endereco = ref('')
const plano = ref('TESTE')
const maxUsuarios = ref(2)
const usernameDono = ref('')
const passwordDono = ref('')
const erro = ref('')

watch(() => props.isOpen, (aberto) => {
  if (aberto) {
    nomeEmpresa.value = ''
    nomeDono.value = ''
    telefoneDono.value = '+244 '
    endereco.value = ''
    plano.value = 'TESTE'
    maxUsuarios.value = 2
    usernameDono.value = ''
    passwordDono.value = ''
    erro.value = ''
  }
})

// Auto sugerir limite com base no plano
watch(plano, (novoPlano) => {
  if (novoPlano === 'BASICO') maxUsuarios.value = 1
  else if (novoPlano === 'TESTE') maxUsuarios.value = 2
  else if (novoPlano === 'PRO') maxUsuarios.value = 3
  else if (novoPlano === 'ILIMITADO') maxUsuarios.value = 10
})

const submeter = () => {
  if (!nomeEmpresa.value.trim()) {
    erro.value = 'O nome da loja/empresa é obrigatório.'
    return
  }
  if (!usernameDono.value.trim()) {
    erro.value = 'O nome de utilizador do Dono é obrigatório.'
    return
  }
  if (!passwordDono.value.trim() || passwordDono.value.trim().length < 4) {
    erro.value = 'A palavra-passe do Dono deve ter pelo menos 4 caracteres.'
    return
  }

  erro.value = ''
  emit('cadastrar-empresa', {
    nome_empresa: nomeEmpresa.value.trim(),
    nome_dono: nomeDono.value.trim() || usernameDono.value.trim(),
    telefone_dono: telefoneDono.value.trim(),
    endereco: endereco.value.trim(),
    plano: plano.value,
    max_usuarios: Number(maxUsuarios.value || 2),
    username_dono: usernameDono.value.trim().toLowerCase(),
    password_dono: passwordDono.value.trim()
  })
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm overflow-y-auto">
    <div class="relative w-full max-w-lg bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col my-8">
      
      <!-- Cabeçalho -->
      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20 flex items-center justify-center text-lg font-black">
            🏢
          </div>
          <div>
            <h3 class="text-sm font-black text-white">Cadastrar Nova Loja Cliente</h3>
            <p class="text-[11px] text-slate-400">Criar empresa e conta de Dono na plataforma SaaS</p>
          </div>
        </div>
        <button 
          @click="emit('close')"
          class="w-7 h-7 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center text-xs font-bold transition-all"
        >
          ✕
        </button>
      </div>

      <!-- Erro -->
      <div v-if="erro" class="mt-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-semibold">
        {{ erro }}
      </div>

      <form @submit.prevent="submeter" class="mt-4 space-y-3.5">
        
        <!-- Dados da Loja -->
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">Nome da Empresa / Estabelecimento *</label>
          <input 
            type="text" 
            v-model="nomeEmpresa"
            placeholder="Ex: Comercial & Depósito Cazenga"
            class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500 font-semibold"
          />
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">WhatsApp do Dono *</label>
            <input 
              type="text" 
              v-model="telefoneDono"
              placeholder="+244 923 000 000"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500"
            />
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">Localização / Bairro</label>
            <input 
              type="text" 
              v-model="endereco"
              placeholder="Ex: Luanda, Viana"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500"
            />
          </div>
        </div>

        <!-- Plano e Limite de Caixas -->
        <div class="grid grid-cols-2 gap-3 pt-1">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">Plano de Subscrição</label>
            <select 
              v-model="plano"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500 font-bold"
            >
              <option value="TESTE">Teste Gratuito (14 dias)</option>
              <option value="BASICO">Plano Básico (1 Caixa)</option>
              <option value="PRO">Plano Pro (até 3 Caixas)</option>
              <option value="ILIMITADO">Plano Ilimitado</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1">Limite de Caixas / Users</label>
            <input 
              type="number" 
              v-model="maxUsuarios"
              min="1"
              max="100"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-purple-400 font-bold focus:outline-none focus:border-purple-500"
            />
          </div>
        </div>

        <!-- Separador de Acesso do Dono -->
        <div class="pt-3 border-t border-slate-800">
          <span class="text-[10px] font-black uppercase tracking-wider text-purple-400 block mb-2.5">
            🔑 Credenciais de Acesso do Dono da Loja
          </span>
          
          <div class="space-y-3">
            <div>
              <label class="block text-xs font-bold text-slate-300 mb-1">Nome Completo do Proprietário</label>
              <input 
                type="text" 
                v-model="nomeDono"
                placeholder="Ex: António Manuel Silva"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500"
              />
            </div>

            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-bold text-slate-300 mb-1">Utilizador / Login *</label>
                <input 
                  type="text" 
                  v-model="usernameDono"
                  placeholder="ex: dono_cazenga"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-emerald-400 font-bold focus:outline-none focus:border-purple-500 lowercase"
                />
              </div>
              <div>
                <label class="block text-xs font-bold text-slate-300 mb-1">Palavra-passe Inicial *</label>
                <input 
                  type="text" 
                  v-model="passwordDono"
                  placeholder="Ex: 123456"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white font-mono focus:outline-none focus:border-purple-500"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- Botões -->
        <div class="pt-4 border-t border-slate-800 flex items-center justify-end gap-2.5">
          <button 
            type="button" 
            @click="emit('close')"
            class="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-400 hover:text-white hover:bg-slate-800 transition-all"
          >
            Cancelar
          </button>
          <button 
            type="submit" 
            :disabled="loading"
            class="px-5 py-2.5 rounded-xl text-xs font-black bg-purple-600 hover:bg-purple-500 text-white transition-all shadow-lg shadow-purple-600/20 active:scale-95 flex items-center gap-1.5"
          >
            <span>✨</span> {{ loading ? 'A Criar Loja...' : 'Criar Empresa & Ativar Dono' }}
          </button>
        </div>

      </form>
    </div>
  </div>
</template>
