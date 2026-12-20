<template>
  <div class="page no-tab">
    <NavBar title="我的订单" />

    <div class="chip-row">
      <button
        v-for="tab in statusTabs"
        :key="tab.value"
        class="chip"
        :class="{ active: activeStatus === tab.value }"
        type="button"
        @click="selectStatus(tab.value)"
      >
        {{ tab.label }}
      </button>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>
    <template v-else>
      <RouterLink
        v-for="order in list"
        :key="order.id"
        class="order-card card"
        :to="`/orders/${order.id}`"
      >
        <div class="row-between order-head">
          <div>
            <h3>{{ order.task_title }}</h3>
            <p class="muted">{{ order.order_no }}</p>
          </div>
          <span class="tag" :class="`status-${order.status}`">
            {{ orderStatusText[order.status] || order.status }}
          </span>
        </div>
        <div class="order-grid">
          <div><span>份数</span><strong>{{ order.units }}</strong></div>
          <div><span>消耗积分</span><strong>{{ formatPoints(order.amount) }}</strong></div>
          <div><span>预计收益</span><strong>+{{ formatPoints(order.expected_reward) }}</strong></div>
          <div><span>已入账</span><strong>+{{ formatPoints(order.received_reward) }}</strong></div>
        </div>
        <div class="row-between muted order-foot">
          <span>{{ formatDate(order.start_at) }} 开始</span>
          <span>到期 {{ formatDate(order.end_at) }}</span>
        </div>
      </RouterLink>

      <EmptyState v-if="!list.length" icon="🧾" text="还没有订单，去积分计划看看吧" />

      <button
        v-if="page < pages"
        class="btn btn-ghost more-button"
        type="button"
        :disabled="loading"
        @click="loadMore"
      >
        {{ loading ? '加载中...' : '加载更多' }}
      </button>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getOrders } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { formatDate, formatPoints, orderStatusText } from '../utils/format'

const statusTabs = [
  { value: '', label: '全部' },
  { value: 'running', label: '运行中' },
  { value: 'settled', label: '已结算' },
  { value: 'cancelled', label: '已撤销' }
]

const activeStatus = ref('')
const list = ref([])
const page = ref(1)
const pages = ref(0)
const loading = ref(false)

async function load(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    list.value = []
  }
  try {
    const params = { page: page.value, size: 10 }
    if (activeStatus.value) params.status = activeStatus.value
    const data = await getOrders(params)
    list.value = reset ? data.list : [...list.value, ...data.list]
    pages.value = data.pages
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

function selectStatus(value) {
  if (activeStatus.value === value) return
  activeStatus.value = value
  load(true)
}

function loadMore() {
  if (loading.value || page.value >= pages.value) return
  page.value += 1
  load()
}

onMounted(() => load(true))
</script>

<style scoped>
.order-card {
  display: block;
  margin-bottom: 12px;
}

.order-head {
  align-items: flex-start;
}

.order-head h3 {
  margin: 0 0 4px;
  font-size: 16px;
}

.order-head p {
  margin: 0;
  font-size: 11px;
}

.status-running {
  background: var(--primary-soft);
  color: var(--primary);
}

.status-settled {
  background: #eef8f1;
  color: #198754;
}

.status-cancelled {
  background: #fdecea;
  color: #c0392b;
}

.order-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
  margin: 14px 0 12px;
}

.order-grid div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.order-grid span {
  color: var(--muted);
  font-size: 11px;
}

.order-grid strong {
  font-size: 12px;
  white-space: nowrap;
}

.order-foot {
  padding-top: 10px;
  border-top: 1px solid var(--border);
  font-size: 11px;
}

.more-button {
  margin-top: 16px;
}
</style>
