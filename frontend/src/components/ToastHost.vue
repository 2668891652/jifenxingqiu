<template>
  <div class="toast-host">
    <TransitionGroup name="toast">
      <div v-for="item in items" :key="item.id" class="toast" :class="`toast-${item.type}`">
        {{ item.message }}
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'

const items = ref([])
let sequence = 0
const timers = new Map()

function removeToast(id) {
  items.value = items.value.filter((item) => item.id !== id)
  const timer = timers.get(id)
  if (timer) {
    clearTimeout(timer)
    timers.delete(id)
  }
}

function onToast(event) {
  const id = ++sequence
  const detail = event.detail || {}
  items.value.push({
    id,
    message: detail.message || '操作失败',
    type: detail.type || 'info'
  })
  const timer = setTimeout(() => removeToast(id), 2600)
  timers.set(id, timer)
}

onMounted(() => window.addEventListener('app-toast', onToast))
onUnmounted(() => {
  window.removeEventListener('app-toast', onToast)
  timers.forEach((timer) => clearTimeout(timer))
  timers.clear()
})
</script>

<style scoped>
.toast-host {
  position: fixed;
  top: 16px;
  left: 50%;
  z-index: 100;
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: min(420px, calc(100% - 32px));
  transform: translateX(-50%);
  pointer-events: none;
}

.toast {
  padding: 11px 14px;
  border-radius: 13px;
  background: rgba(24, 28, 38, 0.92);
  color: #fff;
  font-size: 13px;
  line-height: 1.5;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
}

.toast-success {
  background: rgba(15, 122, 64, 0.94);
}

.toast-error {
  background: rgba(185, 43, 43, 0.95);
}

.toast-enter-active,
.toast-leave-active {
  transition: opacity 0.22s ease, transform 0.22s ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
