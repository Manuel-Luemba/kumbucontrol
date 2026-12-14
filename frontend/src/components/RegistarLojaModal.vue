<script setup>
import { ref, watch } from 'vue'
import axios from 'axios'
import { toast } from '../utils/toast'

const props = defineProps({
  isOpen: Boolean
})

const emit = defineEmits(['close', 'registo-sucesso'])

const loading = ref(false)
const erro = ref('')

const form = ref({
  nome_empresa: '',
  nome_dono: '',
  telefone_dono: '+244 ',
  endereco: '',
  instagram_username: '',
  username_dono: '',
  password_dono: ''
})

watch(() => props.isOpen, (aberto) => {
  if (aberto) {
    erro.value = ''
    form.value = {
      nome_empresa: '',
      nome_dono: '',
      telefone_dono: '+244 ',
      endereco: 'Luanda',
      instagram_username: '',
      username_dono: '',
      password_dono: ''
    }
  }
})

const submeter = async () => {
  if (!form.value.nome_empresa.trim() || !form.value.username_dono.trim() || !form.value.password_dono.trim()) {
    erro.value = 'Preencha o nome da loja, utilizador e palavra-passe.'
    return
  }
  try {
    loading.value = true
    erro.value = ''
    const res = await axios.post('/api/auth/registar-loja', form.value)
    if (res.data?.token && res.data?.usuario) {
      localStorage.setItem('kumbu_token', res.data.token)
      localStorage.setItem('kumbu_user', JSON.stringify(res.data.usuario))
      toast.success(res.data.mensagem || 'Loja criada com 14 dias grátis!', 6000)
      emit('registo-sucesso', res.data.usuario)
      emit('close')
    }
  } catch (err) {
    erro.value = err.response?.data?.erro || 'Não foi possível criar a loja agora. Verifique os dados.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4 overflow-y-auto">
    <div class="bg-slate-900 border border-emerald-500/30 w-full max-w-lg rounded-3xl p-6 shadow-2xl space-y-4 my-6 relative overflow-hidden">
      <div class="absolute top-0 inset-x-0 h-1 bg-gradient-to-r from-emerald-500 via-teal-400 to-purple-500"></div>

      <div class="flex items-center justify-between pb-3 border-b border-slate-800">
        <div>
          <span class="text-[10px] font-black uppercase tracking-widest text-emerald-400">🎁 14 Dias Grátis • Sem Compromisso</span>
          <h3 class="text-base font-black text-white mt-0.5">Criar Minha Loja no KumbuControl</h3>
        </div>
        <button @click="emit('close')" class="w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold text-xs">✕</button>
      </div>

      <div v-if="erro" class="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300 font-semibold">
        ⚠️ {{ erro }}
      </div>

      <form @submit.prevent="submeter" class="space-y-3 text-xs">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block font-bold text-slate-300 mb-1">Nome da Tua Loja *</label>
            <input v-model="form.nome_empresa" type="text" placeholder="Ex: Boutique Luanda Chic" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-emerald-500" required />
          </div>
          <div>
            <label class="block font-bold text-slate-300 mb-1">Teu Nome (Dono) *</label>
            <input v-model="form.nome_dono" type="text" placeholder="Ex: Ana Paula" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-emerald-500" required />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block font-bold text-slate-300 mb-1">Teu WhatsApp *</label>
            <input v-model="form.telefone_dono" type="text" placeholder="+244 9XX XXX XXX" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-emerald-500" required />
          </div>
          <div>
            <label class="block font-bold text-pink-300 mb-1">📸 Instagram (Opcional)</label>
            <input v-model="form.instagram_username" type="text" placeholder="Ex: luandachic_ao" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-pink-500" />
          </div>
        </div>

        <div>
          <label class="block font-bold text-slate-300 mb-1">Bairro / Cidade</label>
          <input v-model="form.endereco" type="text" placeholder="Ex: Kilamba, Talatona, Mutamba..." class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-emerald-500" />
        </div>

        <div class="pt-2 border-t border-slate-800 grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block font-bold text-emerald-400 mb-1">Utilizador para Entrar *</label>
            <input v-model="form.username_dono" type="text" placeholder="Ex: anapaula (sem espaços)" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white font-mono focus:outline-none focus:border-emerald-500" required />
          </div>
          <div>
            <label class="block font-bold text-emerald-400 mb-1">Criar Palavra-passe *</label>
            <input v-model="form.password_dono" type="password" placeholder="Mínimo 4 caracteres" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-emerald-500" required />
          </div>
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="w-full py-3.5 bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 disabled:opacity-50 text-slate-950 font-black rounded-xl text-sm shadow-xl shadow-emerald-500/20 active:scale-[0.98] transition-all mt-2"
        >
          {{ loading ? 'A Criar a Tua Loja...' : '🚀 Criar Loja & Entrar Agora (14 Dias Grátis)' }}
        </button>
      </form>
    </div>
  </div>
</template>
