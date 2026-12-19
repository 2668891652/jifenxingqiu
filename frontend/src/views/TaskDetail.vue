<template>
  <div class="page no-tab">
    <NavBar title="计划详情" />

    <div v-if="loading" class="loading">加载中...</div>

    <template v-else-if="task">
      <section class="detail-hero">
        <div class="detail-cover">{{ task.cover }}</div>
        <span class="tag">{{ task.tag }}</span>
        <span v-if="task.plan_type === 'trial'" class="tag">体验计划</span>
        <h2>{{ task.title }}</h2>
        <p class="muted">{{ task.subtitle }}</p>
      </section>

      <div class="card stat-grid">
        <div><span>周期</span><strong>{{ task.cycle_days }} 天</strong></div>
        <div><span>单份积分</span><strong>{{ formatPoints(task.unit_points) }}</strong></div>
        <div><span>总收益率</span><strong>{{ formatRate(task.total_rate) }}</strong></div>
        <div><span>单份/24小时收益</span><strong>{{ formatPoints(task.daily_reward_per_unit, 2) }}</strong></div>
        <div><span>剩余份数</span><strong>{{ task.remaining_units }}</strong></div>
        <div><span>每人限购</span><strong>{{ task.per_user_limit }} 份</strong></div>
        <div><span>每份赠碎片</span><strong>{{ task.fragment_reward || 0 }}</strong></div>
      </div>

      <p v-if="isAdmin" class="hint muted admin-rule">
        管理员账号不受每人限购、最少份数和剩余份数限制，只要积分足够即可认购。
      </p>

      <div class="card">
        <h3>计划说明</h3>
        <p class="muted pre-wrap">{{ task.description }}</p>
      </div>

      <div class="card calc-card">
        <div class="row-between">
          <h3>认购计算</h3>
          <span class="muted">我的积分 {{ formatPoints(walletPoints) }}</span>
        </div>
        <div class="row-between calc-row">
          <span>认购份数</span>
          <div class="stepper">
            <button type="button" :disabled="units <= minUnits" @click="step(-1)">−</button>
            <strong>{{ units }}</strong>
            <button type="button" :disabled="units >= maxUnits" @click="step(1)">＋</button>
          </div>
        </div>
        <div class="row-between calc-row">
          <span class="muted">认购消耗（到期不返还）</span>
          <strong>{{ formatPoints(cost) }} 积分</strong>
        </div>
        <div class="row-between calc-row">
          <span class="muted">预计总收益</span>
          <strong class="amount-positive">+{{ formatPoints(expected, 2) }} 积分</strong>
        </div>
        <div class="row-between calc-row">
          <span class="muted">预计赠送碎片</span>
          <strong>{{ expectedFragments }} 碎片</strong>
        </div>
        <p class="hint muted">
          购买后每 24 小时产出一次，第一期在购买满 24 小时后；到期收益会在访问钱包/订单时自动入账，到期后不返还认购所用的积分。
        </p>
      </div>

      <p v-if="!identityVerified" class="identity-tip">
        未完成身份认证，暂不能认购计划。
        <RouterLink class="link" to="/settings">去认证 ›</RouterLink>
      </p>

      <div class="bottom-action">
        <button class="btn" type="button" :disabled="!canSubmit || submitting" @click="subscribe">
          {{
            task.sold_out
              && !isAdmin
              ? '已售罄'
              : submitting
                ? '认购中...'
                : `立即认购 · ${formatPoints(cost)} 积分`
          }}
        </button>
      </div>
    </template>

    <EmptyState v-else text="计划不存在或已下架" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getTask, getWallet, subscribeTask } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { useUserStore } from '../stores/user'
import { formatPoints, formatRate } from '../utils/format'
import { ensureIdentity } from '../utils/identity'
import { showToast } from '../utils/toast'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const task = ref(null)
const walletPoints = ref(0)
const units = ref(1)
const loading = ref(true)
const submitting = ref(false)
const identityVerified = computed(() => Boolean(userStore.user?.identity_verified))
const isAdmin = computed(() => Boolean(userStore.user?.is_admin))
const minUnits = computed(() =>
  isAdmin.value ? 1 : Number(task.value?.min_units || 1)
)

const maxUnits = computed(() => {
  if (!task.value) return 0
  if (isAdmin.value) {
    const unitPoints = Number(task.value.unit_points || 0)
    return unitPoints > 0 ? Math.max(0, Math.floor(walletPoints.value / unitPoints)) : 0
  }
  const limitLeft = task.value.per_user_limit - (task.value.my_units || 0)
  return Math.max(0, Math.min(task.value.remaining_units, limitLeft))
})

const cost = computed(() => (task.value?.unit_points || 0) * units.value)

const expected = computed(() => {
  if (!task.value) return 0
  const raw = cost.value * Number(task.value.total_rate)
  return Math.round((raw + Number.EPSILON) * 100) / 100
})
const expectedFragments = computed(
  () => (task.value?.fragment_reward || 0) * units.value
)

const canSubmit = computed(() => {
  if (!task.value) return false
  if (isAdmin.value) {
    return (
      units.value >= 1 &&
      units.value <= maxUnits.value &&
      walletPoints.value >= cost.value
    )
  }
  return (
    !task.value.sold_out &&
    units.value >= task.value.min_units &&
    units.value <= maxUnits.value &&
    walletPoints.value >= cost.value
  )
})

async function load() {
  loading.value = true
  try {
    const [taskData, walletData] = await Promise.all([
      getTask(route.params.id),
      getWallet()
    ])
    task.value = taskData
    walletPoints.value = walletData.points
    units.value = isAdmin.value ? 1 : taskData.min_units
  } catch {
    task.value = null
  } finally {
    loading.value = false
  }
}

function step(delta) {
  if (!task.value) return
  const next = units.value + delta
  if (next < minUnits.value || next > maxUnits.value) return
  units.value = next
}

async function subscribe() {
  if (!ensureIdentity(userStore, router)) return
  if (!task.value || submitting.value || !canSubmit.value) return
  submitting.value = true
  try {
    const order = await subscribeTask(task.value.id, { units: units.value })
    showToast('认购成功', 'success')
    router.replace(`/orders/${order.id}`)
  } catch {
    // 拦截器已提示（例如积分不足、超出限购）
  } finally {
    submitting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.detail-hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0 20px;
  text-align: center;
}

.detail-cover {
  display: grid;
  place-items: center;
  width: 82px;
  height: 82px;
  margin-bottom: 12px;
  border-radius: 28px;
  background: linear-gradient(145deg, var(--primary-soft), #fff);
  box-shadow: var(--shadow);
  font-size: 42px;
}

.detail-hero h2 {
  margin: 10px 0 4px;
  font-size: 22px;
}

.detail-hero p {
  margin: 0;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px 12px;
  margin-bottom: 12px;
}

.stat-grid div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-grid span {
  color: var(--muted);
  font-size: 12px;
}

.stat-grid strong {
  font-size: 16px;
}

.card h3 {
  margin: 0 0 8px;
  font-size: 16px;
}

.card + .card {
  margin-top: 12px;
}

.calc-card {
  margin-top: 12px;
}

.calc-row {
  margin-top: 14px;
}

.stepper {
  display: flex;
  align-items: center;
  gap: 14px;
}

.stepper button {
  width: 32px;
  height: 32px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: #fff;
  color: var(--text);
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
}

.stepper button:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.hint {
  margin: 14px 0 0;
  line-height: 1.7;
}

.admin-rule {
  margin: 0 0 12px;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--primary-soft);
}

.bottom-action {
  position: sticky;
  bottom: 0;
  margin: 18px -16px -32px;
  padding: 12px 16px calc(16px + env(safe-area-inset-bottom));
  background: linear-gradient(to top, var(--bg) 72%, transparent);
}
</style>
