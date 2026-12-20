<template>
  <div class="page no-tab">
    <NavBar title="我的积分" />

    <div v-if="loadingWallet && !wallet" class="loading">加载中...</div>
    <section v-else class="wallet-hero">
      <div class="wallet-label">可用积分</div>
      <div class="wallet-points">{{ formatPoints(wallet?.points) }}</div>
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
      <div class="wallet-actions">
        <button class="wallet-action" type="button" @click="openAction('recharge')">
          ＋ 充值
        </button>
        <button class="wallet-action ghost" type="button" @click="openAction('withdraw')">
          提现
        </button>
        <button class="wallet-action ghost" type="button" @click="openAction('transfer')">
          转赠
        </button>
      </div>
      <p class="wallet-note">
        充值、提现提交后需管理员审核；转赠即时到账。
      </p>
      <p v-if="!identityVerified" class="wallet-identity-tip">
        未完成身份认证，暂不能充值、提现或转赠。
        <RouterLink class="wallet-identity-link" to="/settings">去认证 ›</RouterLink>
      </p>
    </section>

    <div v-if="wallet" class="card fragment-card">
      <div class="fragment-icon">🪐</div>
      <div class="grow">
        <strong>星球碎片</strong>
        <p class="muted fragment-tip">
          认购积分计划可获得；使用时只能赠送给直推下级体验计划。
        </p>
      </div>
      <div class="fragment-side">
        <div class="fragment-count">{{ wallet.fragments ?? 0 }}</div>
        <button
          class="btn btn-ghost btn-small fragment-gift-button"
          type="button"
          @click="openGiftModal"
        >
          赠送给直推下级
        </button>
      </div>
    </div>

    <div class="section-head">
      <h2>充值提现记录</h2>
      <span class="muted">提交后需管理员审核</span>
    </div>

    <div class="card request-card">
      <div v-for="req in requests" :key="req.id" class="request-row">
        <div class="request-kind" :class="req.kind">
          {{ req.kind === 'recharge' ? '充' : '提' }}
        </div>
        <div class="grow">
          <div class="request-head">
            <strong :class="req.kind === 'recharge' ? 'amount-positive' : 'amount-negative'">
              {{ req.kind === 'recharge' ? '+' : '-' }}{{ formatPoints(req.amount) }}
            </strong>
            <span class="tag request-status" :class="req.status">
              {{ requestStatusLabel(req.status) }}
            </span>
          </div>
          <div class="muted request-date">
            申请时间 {{ formatDate(req.created_at, true) }}
          </div>
          <div v-if="req.reviewed_at" class="muted request-date">
            审核时间 {{ formatDate(req.reviewed_at, true) }}
          </div>
          <div v-if="req.status === 'rejected' && req.reject_reason" class="muted request-reason">
            拒绝原因：{{ req.reject_reason }}
          </div>
          <div v-if="req.remark" class="muted request-date">
            备注：{{ req.remark }}
          </div>
        </div>
      </div>

      <div v-if="requestsLoading && !requests.length" class="loading">加载中...</div>
      <EmptyState v-if="!requestsLoading && !requests.length" icon="🧾" text="暂无充值或提现申请" />

      <button
        v-if="requestPage < requestPages"
        class="btn btn-ghost more-button"
        type="button"
        :disabled="requestsLoading"
        @click="loadMoreRequests"
      >
        {{ requestsLoading ? '加载中...' : '加载更多' }}
      </button>
    </div>
    <div class="chip-row">
      <button
        v-for="item in filterTabs"
        :key="item.value"
        class="chip"
        :class="{ active: filter === item.value }"
        type="button"
        @click="selectFilter(item.value)"
      >
        {{ item.label }}
      </button>
    </div>

    <div class="card tx-card">
      <div v-for="tx in list" :key="tx.id" class="tx-row">
        <div class="tx-icon">{{ kindIcon(tx.kind) }}</div>
        <div class="grow">
          <div class="tx-title">{{ kindLabel(tx.kind) }}</div>
          <div class="muted tx-remark">{{ tx.remark || '—' }}</div>
          <div class="muted tx-date">{{ formatDate(tx.created_at, true) }}</div>
        </div>
        <div class="text-right">
          <div :class="tx.amount > 0 ? 'amount-positive' : 'amount-negative'">
            {{ tx.amount > 0 ? '+' : '' }}{{ formatPoints(tx.amount) }}
          </div>
          <div class="muted tx-balance">余额 {{ formatPoints(tx.balance_after) }}</div>
        </div>
      </div>

      <div v-if="loading && !list.length" class="loading">加载中...</div>
      <EmptyState v-if="!loading && !list.length" icon="🧾" text="暂无流水记录" />

      <button
        v-if="page < pages"
        class="btn btn-ghost more-button"
        type="button"
        :disabled="loading"
        @click="loadMore"
      >
        {{ loading ? '加载中...' : '加载更多' }}
      </button>
    </div>

    <WalletActionModal
      v-if="actionModal"
      :type="actionModal"
      :wallet="wallet"
      :available-to-withdraw="availableToWithdraw"
      @close="closeAction"
      @submitted="onActionSubmitted"
    />

    <WalletGiftModal
      v-if="giftModalOpen"
      :wallet="wallet"
      @close="closeGiftModal"
      @gifted="onGiftSubmitted"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getWallet, getWalletRequests, getWalletTransactions } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import WalletActionModal from '../components/WalletActionModal.vue'
import WalletGiftModal from '../components/WalletGiftModal.vue'
import { useUserStore } from '../stores/user'
import { formatDate, formatPoints, kindIcon, kindLabel } from '../utils/format'
import { ensureIdentity } from '../utils/identity'
import { showToast } from '../utils/toast'
import { walletRequestStatusLabel as requestStatusLabel } from '../utils/wallet'

const router = useRouter()
const userStore = useUserStore()
const filterTabs = [
  { value: '', label: '全部' },
  { value: 'task_reward', label: '收益' },
  { value: 'task_spend', label: '支出' },
  { value: 'principal_back', label: '历史本金' },
  { value: 'recharge', label: '充值' },
  { value: 'withdraw', label: '提现' },
  { value: 'transfer', label: '转赠' },
  { value: 'team_commission', label: '团队奖励' },
  { value: 'svip_privilege', label: 'SVIP奖励' },
  { value: 'mall_spend', label: '兑换' },
  { value: 'register_gift', label: '注册' }
]

const wallet = ref(null)
const list = ref([])
const filter = ref('')
const page = ref(1)
const pages = ref(0)
const loading = ref(false)
const loadingWallet = ref(true)
const requests = ref([])
const requestPage = ref(1)
const requestPages = ref(0)
const requestsLoading = ref(false)
const actionModal = ref('')
const giftModalOpen = ref(false)
const hasPayPassword = computed(() => Boolean(userStore.user?.has_pay_password))
const identityVerified = computed(() => Boolean(userStore.user?.identity_verified))
const availableToWithdraw = computed(() =>
  Math.max(0, Number(wallet.value?.points || 0) - Number(wallet.value?.pending_withdraw || 0))
)

function openAction(type) {
  if (!ensureIdentity(userStore, router)) return
  if (type !== 'recharge' && !hasPayPassword.value) {
    showToast('请先设置支付密码', 'error')
    router.push('/settings')
    return
  }
  actionModal.value = type
}

function closeAction() {
  actionModal.value = ''
}

async function onActionSubmitted() {
  actionModal.value = ''
  filter.value = ''
  await Promise.all([loadWallet(), loadTransactions(true), loadRequests(true)])
}

async function loadWallet() {
  try {
    wallet.value = await getWallet()
  } catch {
    // 拦截器已提示
  } finally {
    loadingWallet.value = false
  }
}

async function loadTransactions(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    list.value = []
  }
  try {
    const params = { page: page.value, size: 12 }
    if (filter.value) params.kind = filter.value
    const data = await getWalletTransactions(params)
    list.value = reset ? data.list : [...list.value, ...data.list]
    pages.value = data.pages
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

async function loadRequests(reset = false) {
  if (requestsLoading.value) return
  requestsLoading.value = true
  if (reset) {
    requestPage.value = 1
    requests.value = []
  }
  try {
    const data = await getWalletRequests({
      page: requestPage.value,
      size: 10
    })
    requests.value = reset ? data.list : [...requests.value, ...data.list]
    requestPages.value = data.pages
  } catch {
    // 拦截器已提示
  } finally {
    requestsLoading.value = false
  }
}

function loadMoreRequests() {
  if (requestsLoading.value || requestPage.value >= requestPages.value) return
  requestPage.value += 1
  loadRequests()
}

function selectFilter(value) {
  if (filter.value === value) return
  filter.value = value
  loadTransactions(true)
}

function loadMore() {
  if (loading.value || page.value >= pages.value) return
  page.value += 1
  loadTransactions()
}

function openGiftModal() {
  if (!ensureIdentity(userStore, router)) return
  if (Number(wallet.value?.fragments || 0) < 1) {
    showToast('星球碎片不足', 'error')
    return
  }
  giftModalOpen.value = true
}

function closeGiftModal() {
  giftModalOpen.value = false
}

async function onGiftSubmitted() {
  giftModalOpen.value = false
  await loadWallet()
}

onMounted(async () => {
  await loadWallet()
  await Promise.all([loadTransactions(true), loadRequests(true)])
})
</script>

<style scoped>
.wallet-hero {
  padding: 20px;
  border-radius: 22px;
  background: linear-gradient(135deg, var(--primary), var(--primary-2));
  box-shadow: 0 16px 34px color-mix(in srgb, var(--primary) 28%, transparent);
  color: #fff;
}

.wallet-label {
  font-size: 13px;
  opacity: 0.85;
}

.wallet-points {
  margin: 6px 0 16px;
  font-size: 40px;
  font-weight: 800;
  letter-spacing: -0.03em;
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

.wallet-note {
  margin: 16px 0 0;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.2);
  font-size: 11px;
  line-height: 1.6;
  opacity: 0.85;
}

.wallet-identity-tip {
  margin: 10px 0 0;
  padding: 9px 11px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
  font-size: 12px;
  line-height: 1.6;
}

.wallet-identity-link {
  color: #fff;
  font-weight: 700;
  text-decoration: underline;
}

.fragment-card {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 12px 14px;
}

.fragment-icon {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: var(--primary-soft);
  font-size: 20px;
}

.fragment-tip {
  margin: 2px 0 0;
  font-size: 11px;
  line-height: 1.5;
}

.fragment-count {
  flex: 0 0 auto;
  color: var(--primary);
  font-size: 20px;
  font-weight: 800;
}

.fragment-side {
  display: flex;
  flex: 0 0 auto;
  flex-direction: column;
  align-items: flex-end;
  gap: 6px;
}

.fragment-gift-button {
  width: auto;
  min-height: 32px;
  padding: 5px 10px;
  font-size: 11px;
  white-space: nowrap;
}

.wallet-actions {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 14px;
}

.wallet-action {
  min-height: 38px;
  padding: 8px 6px;
  border: 0;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.92);
  color: var(--primary);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.wallet-action.ghost {
  background: rgba(255, 255, 255, 0.16);
  color: #fff;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.35);
}

.tx-card {
  padding-top: 4px;
  padding-bottom: 4px;
}

.tx-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 13px 0;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}

.tx-row:last-child {
  border-bottom: 0;
}

.tx-icon {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 12px;
  background: var(--primary-soft);
  font-size: 16px;
}

.tx-title {
  font-weight: 600;
}

.tx-remark {
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tx-date,
.tx-balance {
  margin-top: 2px;
  font-size: 11px;
}

.more-button {
  margin: 10px 0 12px;
}

.request-card {
  padding: 4px 14px;
}

.request-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}

.request-kind {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 700;
}

.request-kind.recharge {
  background: var(--primary-soft);
  color: var(--primary);
}

.request-kind.withdraw {
  background: #fff1f0;
  color: #d4380d;
}

.request-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.request-date {
  margin-top: 2px;
  font-size: 11px;
}

.request-reason {
  margin-top: 3px;
  color: #d4380d;
  font-size: 11px;
}

.request-status.pending {
  background: #fff7e6;
  color: #b45309;
}

.request-status.approved {
  background: var(--primary-soft);
  color: var(--primary);
}

.request-status.rejected {
  background: #fff1f0;
  color: #d4380d;
}
</style>
