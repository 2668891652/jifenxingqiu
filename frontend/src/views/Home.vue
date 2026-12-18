<template>
  <div class="page home-page">
    <header class="home-header">
      <div>
        <p class="home-greeting">{{ greeting }}，{{ nickname }}</p>
        <h1>今天也来攒点积分吧</h1>
      </div>
      <div class="home-avatar">
        <img v-if="userAvatar" :src="userAvatar" alt="头像" />
        <template v-else>{{ nickname.slice(0, 1) }}</template>
      </div>
    </header>

    <div v-if="loading && !wallet" class="loading">加载中...</div>

    <template v-else>
      <section class="wallet-card">
        <div class="wallet-card-head">
          <span>我的积分</span>
          <RouterLink class="wallet-link" to="/wallet">明细 ›</RouterLink>
        </div>
        <div class="wallet-points">
          {{ formatPoints(wallet?.points) }}
          <small>积分</small>
        </div>
        <div class="wallet-meta">
          <div>
            <span>累计收益</span>
            <strong>{{ formatPoints(wallet?.total_reward) }}</strong>
          </div>
          <div>
            <span>待入账</span>
            <strong>{{ formatPoints(wallet?.pending_reward) }}</strong>
          </div>
          <div>
            <span>近24小时收益</span>
            <strong>{{ formatPoints(wallet?.last_24h_reward) }}</strong>
          </div>
        </div>
      </section>

      <div class="quick-grid">
        <RouterLink class="quick-item" to="/contact">
          <span class="quick-icon">💬</span>
          <span class="quick-label">联系我们</span>
          <span class="quick-hint">答疑 / 反馈</span>
        </RouterLink>
        <RouterLink class="quick-item" to="/tasks">
          <span class="quick-icon">📈</span>
          <span class="quick-label">积分计划</span>
          <span class="quick-hint">看收益</span>
        </RouterLink>
        <RouterLink class="quick-item" to="/mall">
          <span class="quick-icon">🛍️</span>
          <span class="quick-label">积分商城</span>
          <span class="quick-hint">去兑换</span>
        </RouterLink>
        <RouterLink class="quick-item" to="/orders">
          <span class="quick-icon">🧾</span>
          <span class="quick-label">我的订单</span>
          <span class="quick-hint">查进度</span>
        </RouterLink>
      </div>

      <RouterLink class="invite-banner" to="/invite">
        <span class="invite-banner-icon">🎉</span>
        <span class="grow">
          <strong>邀请好友一起攒积分</strong>
          <small>好友注册成功，自动加入你的团队</small>
        </span>
        <span class="invite-banner-arrow">去邀请 ›</span>
      </RouterLink>

      <div class="section-head">
        <h2>公告</h2>
        <RouterLink class="link" to="/announcements">全部 ›</RouterLink>
      </div>
      <div class="card notice-card">
        <RouterLink
          v-for="notice in home?.notices || []"
          :key="notice.id"
          class="notice-item"
          :to="`/announcements/${notice.id}`"
        >
          <span v-if="notice.is_top" class="notice-top">置顶</span>
          <span class="grow notice-title">{{ notice.title }}</span>
          <span class="muted">{{ formatDate(notice.published_at) }}</span>
        </RouterLink>
        <div v-if="!(home?.notices || []).length" class="empty">还没有公告</div>
      </div>

      <div class="section-head">
        <h2>推荐计划</h2>
        <RouterLink class="link" to="/tasks">查看全部 ›</RouterLink>
      </div>
      <TaskCard v-for="task in tasks" :key="task.id" :task="task" />
      <div v-if="!tasks.length" class="empty">暂无积分计划</div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { getHome, getTasks, getWallet } from '../api'
import TaskCard from '../components/TaskCard.vue'
import { useUserStore } from '../stores/user'
import { formatDate, formatPoints } from '../utils/format'

const userStore = useUserStore()
const home = ref(null)
const wallet = ref(null)
const tasks = ref([])
const loading = ref(true)

const nickname = computed(() => userStore.user?.nickname || '同学')
const userAvatar = computed(() => userStore.user?.avatar || '')
const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 12) return '早上好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

async function load() {
  loading.value = true
  try {
    const [homeData, walletData, taskData] = await Promise.all([
      getHome(),
      getWallet(),
      getTasks({ page: 1, size: 3 })
    ])
    home.value = homeData
    wallet.value = walletData
    tasks.value = taskData.list
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.home-page {
  background:
    radial-gradient(circle at 85% 0%, var(--primary-soft), transparent 34%),
    var(--bg);
}

.home-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 6px 0 18px;
}

.home-greeting {
  margin: 0 0 5px;
  color: var(--muted);
  font-size: 13px;
}

.home-header h1 {
  margin: 0;
  font-size: 22px;
  letter-spacing: -0.02em;
}

.home-avatar {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 46px;
  height: 46px;
  overflow: hidden;
  border: 3px solid #fff;
  border-radius: 50%;
  background: var(--primary-soft);
  box-shadow: var(--shadow);
  color: var(--primary);
  font-size: 18px;
  font-weight: 700;
}

.home-avatar img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.wallet-card {
  padding: 18px;
  border-radius: 22px;
  background: linear-gradient(135deg, var(--primary), var(--primary-2));
  box-shadow: 0 16px 34px color-mix(in srgb, var(--primary) 30%, transparent);
  color: #fff;
}

.wallet-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  opacity: 0.92;
}

.wallet-link {
  color: #fff;
  font-weight: 600;
}

.wallet-points {
  margin: 8px 0 18px;
  font-size: 40px;
  font-weight: 800;
  letter-spacing: -0.03em;
}

.wallet-points small {
  margin-left: 6px;
  font-size: 13px;
  font-weight: 500;
  opacity: 0.85;
}

.wallet-meta {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  padding-top: 13px;
  border-top: 1px solid rgba(255, 255, 255, 0.2);
}

.wallet-meta div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.wallet-meta span {
  font-size: 11px;
  opacity: 0.8;
}

.wallet-meta strong {
  font-size: 15px;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin: 14px 0 4px;
}

.quick-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 4px;
  border-radius: 16px;
  background: var(--card);
  box-shadow: var(--shadow);
  text-align: center;
}

.quick-icon {
  font-size: 23px;
}

.quick-label {
  font-size: 12px;
  font-weight: 600;
}

.quick-hint {
  color: var(--primary);
  font-size: 10px;
  white-space: nowrap;
}

.invite-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 14px;
  border: 1px solid color-mix(in srgb, var(--primary) 18%, transparent);
  border-radius: 18px;
  background: linear-gradient(135deg, var(--primary-soft), #fff);
  box-shadow: var(--shadow);
}

.invite-banner-icon {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: #fff;
  font-size: 20px;
}

.invite-banner strong {
  display: block;
  font-size: 14px;
}

.invite-banner small {
  display: block;
  margin-top: 3px;
  color: var(--muted);
  font-size: 11px;
}

.invite-banner-arrow {
  flex: 0 0 auto;
  color: var(--primary);
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}

.notice-card {
  padding-top: 8px;
  padding-bottom: 8px;
}

.notice-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 0;
  font-size: 13px;
}

.notice-item + .notice-item {
  border-top: 1px solid var(--border);
}

.notice-top {
  flex: 0 0 auto;
  padding: 1px 6px;
  border-radius: 6px;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 10px;
  font-weight: 600;
}

.notice-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
