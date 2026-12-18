<template>
  <div class="page">
    <header class="page-header">
      <div>
          <h1>我的</h1>
          <p class="muted">管理你的积分与账户</p>
      </div>
    </header>

    <section class="profile-card">
      <div class="profile-avatar">
        <img v-if="user?.avatar" :src="user.avatar" alt="头像" />
        <template v-else>{{ initial }}</template>
      </div>
      <div class="grow">
        <h2>{{ user?.nickname || '同学' }}</h2>
        <p class="profile-phone">{{ maskEmail(user?.email) }}</p>
        <p class="profile-uid">
          用户ID <strong>{{ user?.uid || '—' }}</strong>
          <button v-if="user?.uid" class="copy-uid" type="button" @click="copyUid">复制</button>
        </p>
        <div class="profile-badges">
          <span v-if="user?.is_admin" class="badge">管理员</span>
          <span v-if="user?.identity_verified" class="badge">已认证</span>
          <span class="level-pill" :class="levelClass(user?.level)">
            {{ levelLabel(user?.level) }}
          </span>
          <span v-if="wallet" class="badge">积分 {{ formatPoints(wallet.points) }}</span>
          <span class="badge">星球碎片 {{ user?.fragments || 0 }}</span>
        </div>
      </div>
    </section>

    <div class="card menu-card">
      <RouterLink class="menu-item" to="/settings">
        <span class="menu-icon">👤</span>
        <span class="grow">个人资料与安全</span>
        <span class="muted">头像 / 昵称 / 认证 / 密码 ›</span>
      </RouterLink>
      <RouterLink v-if="user?.is_admin" class="menu-item" to="/admin">
        <span class="menu-icon">🛠️</span>
        <span class="grow">管理后台</span>
        <span class="muted">管理员入口 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/wallet">
        <span class="menu-icon">💰</span>
        <span class="grow">积分明细</span>
        <span class="muted">查看流水 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/addresses">
        <span class="menu-icon">📍</span>
        <span class="grow">我的地址</span>
        <span class="muted">管理收货地址 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/invite">
        <span class="menu-icon">🤝</span>
        <span class="grow">邀请好友</span>
        <span class="muted">邀请有礼 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/orders">
        <span class="menu-icon">🧾</span>
        <span class="grow">我的订单</span>
        <span class="muted">查看计划 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/mall/orders">
        <span class="menu-icon">🎁</span>
        <span class="grow">兑换记录</span>
        <span class="muted">查看 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/contact">
        <span class="menu-icon">💬</span>
        <span class="grow">联系我们</span>
        <span class="muted">答疑 / 反馈 ›</span>
      </RouterLink>
      <RouterLink class="menu-item" to="/announcements">
        <span class="menu-icon">📣</span>
        <span class="grow">公告资讯</span>
        <span class="muted">查看 ›</span>
      </RouterLink>
    </div>

    <div class="card menu-card">
      <button class="menu-item" type="button" @click="toggleTheme">
        <span class="menu-icon">🎨</span>
        <span class="grow">主题切换</span>
        <span class="muted">{{ appStore.theme === 'red' ? '红色' : '蓝色' }} ›</span>
      </button>
      <button class="menu-item danger" type="button" @click="logout">
        <span class="menu-icon">🚪</span>
        <span class="grow">退出登录</span>
      </button>
    </div>

    <p class="muted about">积分星球</p>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getWallet } from '../api'
import { useAppStore } from '../stores/app'
import { useUserStore } from '../stores/user'
import { copyText } from '../utils/clipboard'
import { formatPoints, maskEmail } from '../utils/format'
import { levelClass, levelLabel } from '../utils/levels'
import { showToast } from '../utils/toast'

const router = useRouter()
const userStore = useUserStore()
const appStore = useAppStore()
const wallet = ref(null)

const user = computed(() => userStore.user)
const initial = computed(() => (user.value?.nickname || '积分').slice(0, 1))

async function load() {
  try {
    const [me, walletData] = await Promise.all([userStore.fetchMe(), getWallet()])
    userStore.user = me
    wallet.value = walletData
  } catch {
    // 拦截器已提示
  }
}

function toggleTheme() {
  appStore.toggleTheme()
  showToast(appStore.theme === 'red' ? '已切换为红色主题' : '已切换为蓝色主题', 'success')
}

async function copyUid() {
  if (!user.value?.uid) return
  const ok = await copyText(String(user.value.uid))
  showToast(ok ? '用户ID已复制' : '复制失败，请手动复制', ok ? 'success' : 'error')
}

function logout() {
  userStore.logout()
  showToast('已退出登录', 'success')
  router.replace('/login').catch(() => {
    window.location.href = '/login'
  })
}

onMounted(load)
</script>

<style scoped>
.profile-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px;
  border-radius: 22px;
  background: linear-gradient(135deg, var(--primary-soft), #fff);
  box-shadow: var(--shadow);
}

.profile-avatar {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 62px;
  height: 62px;
  overflow: hidden;
  border-radius: 50%;
  background: linear-gradient(145deg, var(--primary), var(--primary-2));
  color: #fff;
  font-size: 24px;
  font-weight: 700;
}

.profile-avatar img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.profile-card h2 {
  margin: 0;
  font-size: 19px;
}

.profile-phone {
  margin: 4px 0 4px;
  color: var(--muted);
  font-size: 12px;
}

.profile-uid {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 8px;
  color: var(--muted);
  font-size: 12px;
}

.profile-uid strong {
  color: var(--text);
  font-size: 13px;
  letter-spacing: 0.04em;
}

.copy-uid {
  padding: 2px 8px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #fff;
  color: var(--primary);
  font-size: 11px;
  cursor: pointer;
}

.profile-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.badge {
  padding: 3px 8px;
  border-radius: 999px;
  background: #fff;
  color: var(--primary);
  font-size: 11px;
  font-weight: 600;
}

.menu-card {
  margin-top: 12px;
  padding: 4px 16px;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 14px 0;
  border: 0;
  border-bottom: 1px solid var(--border);
  background: transparent;
  color: var(--text);
  font-size: 14px;
  text-align: left;
  cursor: pointer;
}

.menu-item:last-child {
  border-bottom: 0;
}

.menu-icon {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 10px;
  background: var(--primary-soft);
  font-size: 16px;
}

.menu-item .muted {
  font-size: 12px;
}

.menu-item.danger {
  color: var(--danger);
}

.about {
  margin: 22px 0 0;
  line-height: 1.8;
  text-align: center;
}
</style>
