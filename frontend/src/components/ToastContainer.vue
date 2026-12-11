<script setup>
import { toastState, removeToast } from '../utils/toast'
</script>

<template>
  <div class="fixed top-4 right-4 z-[9999] flex flex-col gap-2.5 max-w-sm w-[calc(100%-2rem)] pointer-events-none">
    <TransitionGroup name="toast">
      <div
        v-for="item in toastState.items"
        :key="item.id"
        class="pointer-events-auto rounded-2xl px-4 py-3 shadow-2xl border backdrop-blur-md flex items-start gap-3 text-xs font-semibold transition-all"
        :class="{
          'bg-emerald-950/95 border-emerald-500/40 text-emerald-100': item.type === 'success',
          'bg-rose-950/95 border-rose-500/40 text-rose-100': item.type === 'error',
          'bg-amber-950/95 border-amber-500/40 text-amber-100': item.type === 'warning',
          'bg-slate-900/95 border-slate-700 text-slate-100': item.type === 'info'
        }"
      >
        <span class="text-base leading-none mt-0.5 shrink-0">
          {{ item.type === 'success' ? '✅' : item.type === 'error' ? '❌' : item.type === 'warning' ? '⚠️' : 'ℹ️' }}
        </span>
        <span class="flex-1 leading-relaxed">{{ item.message }}</span>
        <button
          @click="removeToast(item.id)"
          class="text-slate-400 hover:text-white text-xs font-bold px-1 shrink-0"
          aria-label="Fechar notificação"
        >
          ✕
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.25s ease;
}
.toast-enter-from {
  opacity: 0;
  transform: translateX(30px) scale(0.95);
}
.toast-leave-to {
  opacity: 0;
  transform: translateX(30px) scale(0.95);
}
</style>
