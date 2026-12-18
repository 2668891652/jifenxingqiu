<template>
  <nav class="tabbar">
    <RouterLink
      v-for="item in tabs"
      :key="item.path"
      :to="item.path"
      class="tab-item"
      :class="{ active: isActive(item.path) }"
    >
      <span class="tab-icon">{{ item.icon }}</span>
      <span>{{ item.label }}</span>
    </RouterLink>
  </nav>
</template>

<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
const tabs = [
  { path: '/', label: '首页', icon: '🏠' },
  { path: '/tasks', label: '计划', icon: '📈' },
  { path: '/mall', label: '商城', icon: '🛍️' },
  { path: '/me', label: '我的', icon: '👤' }
]

function isActive(path) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}
</script>

<style scoped>
.tabbar {
  position: fixed;
  bottom: 0;
  left: 50%;
  z-index: 50;
  display: flex;
  width: min(480px, 100%);
  padding: 6px 8px calc(6px + env(safe-area-inset-bottom));
  border-top: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(14px);
  transform: translateX(-50%);
}

.tab-item {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 6px 0;
  color: #9aa1b2;
  font-size: 11px;
}

.tab-item.active {
  color: var(--primary);
  font-weight: 700;
}

.tab-icon {
  font-size: 19px;
  line-height: 1.2;
}
</style>
