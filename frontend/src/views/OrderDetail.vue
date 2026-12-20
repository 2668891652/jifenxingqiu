<template>
  <div class="page no-tab">
    <NavBar title="订单详情" />

    <div v-if="loading" class="loading">加载中...</div>

    <template v-else-if="order">
      <section class="card summary-card">
        <div class="row-between">
          <span class="tag" :class="`status-${order.status}`">
            {{ orderStatusText[order.status] || order.status }}
          </span>
          <span class="muted order-no">{{ order.order_no }}</span>
        </div>
        <h2>{{ order.task_title }}</h2>
        <div class="summary-grid">
          <div><span>认购份数</span><strong>{{ order.units }}</strong></div>
          <div>
            <span>{{ order.payment_mode === 'fragments' ? '碎片支付' : '消耗积分' }}</span>
            <strong v-if="order.payment_mode === 'fragments'">
              {{ order.fragments_cost }} 碎片
            </strong>
            <strong v-else>{{ formatPoints(order.amount) }} 积分</strong>
          </div>
          <div><span>预计收益</span><strong class="amount-positive">+{{ formatPoints(order.expected_reward, 2) }}</strong></div>
          <div><span>已入账收益</span><strong>+{{ formatPoints(order.received_reward, 2) }}</strong></div>
          <div><span>赠送碎片</span><strong>{{ order.fragments_gained || 0 }}</strong></div>
        </div>
        <div class="row-between muted date-row">
          <span>开始 {{ formatDate(order.start_at, true) }}</span>
          <span>到期 {{ formatDate(order.end_at, true) }}</span>
        </div>
        <div v-if="order.next_reward_at" class="row-between next-reward-row">
          <span>下次产出</span>
          <span>{{ formatDate(order.next_reward_at, true) }}</span>
        </div>
        <p class="muted hint">
          购买后每 24 小时产出一次；打开钱包或订单时会自动结算到期收益。
        </p>
        <p v-if="order.status === 'cancelled'" class="muted hint revoked-hint">
          该订单已撤销，未到期收益不再入账。
          <template v-if="order.payment_mode === 'fragments'">
            接收方未完成身份认证，赠送的 {{ order.fragments_cost || 1 }} 个星球碎片已退回上级。
          </template>
        </p>
        <p v-else-if="order.payment_mode === 'fragments'" class="muted hint gift-hint">
          该体验计划由直推上级使用星球碎片赠送，未扣除你的积分。
        </p>
      </section>

      <div class="section-head">
        <h2>收益明细</h2>
        <span class="muted">{{ (order.rewards || []).length }} 条</span>
      </div>

      <div class="card rewards-card">
        <div v-for="reward in order.rewards || []" :key="reward.id" class="reward-row">
          <div class="reward-icon">{{ reward.kind === 'daily' ? '📈' : '↩️' }}</div>
          <div class="grow">
            <div>{{ rewardKindText[reward.kind] || reward.kind }}</div>
            <div class="muted reward-date">
              {{ formatDate(reward.due_at, true) }}
              <template v-if="reward.credited_at">
                · 入账 {{ formatDate(reward.credited_at, true) }}
              </template>
            </div>
          </div>
          <div class="text-right">
            <div :class="reward.status === 'credited' ? 'amount-positive' : 'muted'">
              <template v-if="reward.status === 'cancelled'">不计入</template>
              <template v-else>+{{ formatPoints(reward.amount, 2) }}</template>
            </div>
            <div class="muted">{{ rewardStatusText[reward.status] || reward.status }}</div>
          </div>
        </div>
        <EmptyState v-if="!(order.rewards || []).length" text="暂无收益记录" />
      </div>
    </template>

    <EmptyState v-else text="订单不存在" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getOrder } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import {
  formatDate,
  formatPoints,
  orderStatusText,
  rewardKindText,
  rewardStatusText
} from '../utils/format'

const route = useRoute()
const order = ref(null)
const loading = ref(true)

async function load() {
  loading.value = true
  try {
    order.value = await getOrder(route.params.id)
  } catch {
    order.value = null
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.summary-card {
  margin-bottom: 4px;
}

.order-no {
  font-size: 11px;
}

.summary-card h2 {
  margin: 14px 0 16px;
  font-size: 21px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  padding: 14px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.summary-grid div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.summary-grid span {
  color: var(--muted);
  font-size: 12px;
}

.summary-grid strong {
  font-size: 16px;
}

.date-row {
  padding-top: 12px;
  font-size: 11px;
}

.next-reward-row {
  padding-top: 6px;
  color: var(--muted);
  font-size: 11px;
}

.hint {
  margin: 12px 0 0;
  line-height: 1.7;
}

.gift-hint {
  margin-top: 4px;
  color: var(--primary);
}

.revoked-hint {
  margin-top: 4px;
  color: #c0392b;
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

.rewards-card {
  padding-top: 4px;
  padding-bottom: 4px;
}

.reward-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}

.reward-row:last-child {
  border-bottom: 0;
}

.reward-icon {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 12px;
  background: var(--primary-soft);
  font-size: 16px;
}

.reward-date {
  margin-top: 3px;
  font-size: 11px;
}
</style>
