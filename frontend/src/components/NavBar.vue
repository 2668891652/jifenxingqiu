<template>
  <header class="nav-bar">
    <button class="nav-back" type="button" aria-label="返回" @click="goBack">‹</button>
    <h1>{{ title }}</h1>
    <span class="nav-spacer" />
  </header>
</template>

<script setup>
import { useRouter } from 'vue-router'

defineProps({
  title: { type: String, default: '' }
})

const router = useRouter()

function goBack() {
  if (window.history.length > 1) router.back()
  else router.replace('/')
}
</script>

<style scoped>
.nav-bar {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  height: 48px;
  margin: 0 -16px 12px;
  padding: 0 8px;
  background: color-mix(in srgb, var(--bg) 92%, transparent);
  backdrop-filter: blur(12px);
}

.nav-bar h1 {
  flex: 1;
  margin: 0;
  font-size: 17px;
  text-align: center;
}

.nav-back,
.nav-spacer {
  width: 38px;
  height: 38px;
}

.nav-back {
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--text);
  font-size: 32px;
  line-height: 1;
  cursor: pointer;
}

.nav-back:active {
  background: rgba(0, 0, 0, 0.05);
}
</style>
