<template>
  <div class="page no-tab admin-page">
    <header class="admin-header">
      <div class="grow">
        <p class="admin-eyebrow">ADMIN</p>
        <h1>管理后台</h1>
        <p class="muted">管理员：{{ nickname }}</p>
      </div>
      <RouterLink class="btn btn-ghost btn-small admin-back" to="/me">返回前台</RouterLink>
    </header>

    <nav class="admin-tabs">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.path"
        :to="tab.path"
        class="admin-tab"
        :class="{ active: isActive(tab.path) }"
      >
        {{ tab.label }}
      </RouterLink>
    </nav>

    <router-view />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '../../stores/user'

const route = useRoute()
const userStore = useUserStore()

const tabs = [
  { path: '/admin', label: '概览' },
  { path: '/admin/users', label: '用户' },
  { path: '/admin/wallet', label: '充值提现' },
  { path: '/admin/tasks', label: '计划' },
  { path: '/admin/products', label: '商品' },
  { path: '/admin/announcements', label: '公告' },
  { path: '/admin/contact', label: '联系图片' },
  { path: '/admin/email', label: '邮箱配置' }
]

const nickname = computed(() => userStore.user?.nickname || '管理员')

function isActive(path) {
  if (path === '/admin') return route.path === '/admin'
  return route.path.startsWith(path)
}
</script>

<style scoped>
.admin-page {
  padding-top: 18px;
  padding-bottom: 56px;
}

.admin-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.admin-eyebrow {
  margin: 0 0 4px;
  color: var(--primary);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.admin-header h1 {
  margin: 0;
  font-size: 26px;
  letter-spacing: -0.02em;
}

.admin-header .muted {
  margin: 6px 0 0;
  font-size: 12px;
}

.admin-back {
  flex: 0 0 auto;
  width: auto;
  min-height: 36px;
  padding: 6px 12px;
  font-size: 12px;
  white-space: nowrap;
}

.admin-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 2px 0 16px;
  overflow-x: visible;
}

.admin-tab {
  flex: 0 0 auto;
  padding: 8px 14px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #fff;
  color: var(--muted);
  font-size: 13px;
  white-space: nowrap;
}

.admin-tab.active {
  border-color: var(--primary);
  background: var(--primary);
  color: #fff;
  font-weight: 600;
}
</style>
