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

    <AdminModal v-if="actionModal" :title="actionTitle" @close="closeAction">
      <form @submit.prevent="submitAction">
        <div v-if="actionModal === 'transfer'" class="field">
          <label for="wallet-transfer-target">对方用户ID或邮箱</label>
          <input
            id="wallet-transfer-target"
            v-model.trim="actionForm.target"
            class="input"
            maxlength="254"
            placeholder="如 514567 或 friend@example.com"
          />
          <span class="field-help">对方可在“我的”页面查看自己的用户ID；也可以直接填注册邮箱。</span>
        </div>
        <div
          v-if="actionModal === 'recharge' && wallet?.recharge_prompt"
          class="recharge-prompt"
          role="button"
          tabindex="0"
          @click="copyRechargePrompt"
          @keydown.enter.prevent="copyRechargePrompt"
        >
          <div class="recharge-prompt-head">
            <strong>充值提示</strong>
            <span class="copy-badge">点击复制</span>
          </div>
          <p>{{ wallet.recharge_prompt }}</p>
        </div>
        <div class="field">
          <label for="wallet-action-amount">{{ amountLabel }}</label>
          <input
            id="wallet-action-amount"
            v-model="actionForm.amount"
            class="input"
            type="number"
            :min="actionModal === 'recharge' ? MIN_RECHARGE_AMOUNT : MIN_WITHDRAW_TRANSFER_AMOUNT"
            step="0.01"
            inputmode="numeric"
            placeholder="请输入积分数量"
          />
          <span class="field-help">最多支持两位小数；转赠和提现 1 个起。</span>
          <div class="quick-amounts">
            <button
              v-for="value in quickAmounts"
              :key="value"
              class="chip"
              type="button"
              @click="setQuickAmount(value)"
            >
              {{ value }}
            </button>
            <button
              v-if="actionModal === 'withdraw' && availableToWithdraw > 0"
              class="chip"
              type="button"
              @click="fillAll"
            >
              全部
            </button>
          </div>
        </div>
        <div v-if="actionModal === 'recharge'" class="field">
          <label>充值凭证 <span class="required-mark">*</span></label>
          <div class="proof-picker">
            <button class="proof-preview" type="button" @click="pickProof">
              <img v-if="proofPreview" :src="proofPreview" alt="充值凭证预览" />
              <span v-else>＋<br />上传凭证</span>
            </button>
            <div class="proof-info">
              <button class="btn btn-ghost btn-small proof-button" type="button" @click="pickProof">
                {{ proofPreview ? '更换图片' : '选择图片' }}
              </button>
              <span class="field-help">请上传充值转账截图，支持 JPG / PNG / WebP，会自动压缩。</span>
              <button
                v-if="proofPreview"
                class="link-button"
                type="button"
                @click="clearProof"
              >
                移除凭证
              </button>
            </div>
          </div>
          <input
            ref="proofInput"
            class="file-input"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            @change="onProofChange"
          />
        </div>
        <div v-if="actionModal !== 'recharge'" class="field">
          <label for="wallet-pay-password">支付密码</label>
          <input
            id="wallet-pay-password"
            v-model.trim="actionForm.pay_password"
            class="input"
            type="password"
            inputmode="numeric"
            maxlength="6"
            autocomplete="off"
            placeholder="请输入 6 位支付密码"
          />
          <span class="field-help">6 位数字；可在“个人资料与安全”中设置或修改。</span>
        </div>
        <div v-if="actionModal === 'withdraw' || actionModal === 'transfer'" class="field">
          <label for="wallet-action-remark">
            {{ actionModal === 'withdraw' ? '提现备注' : '转赠备注（选填）' }}
          </label>
          <textarea
            v-if="actionModal === 'withdraw'"
            id="wallet-action-remark"
            v-model.trim="actionForm.remark"
            class="input textarea"
            rows="2"
            maxlength="200"
            placeholder="请输入您的bsc链地址"
          />
          <input
            v-else
            id="wallet-action-remark"
            v-model.trim="actionForm.remark"
            class="input"
            maxlength="100"
            placeholder="留一句备注"
          />
        </div>
        <p class="muted action-balance">
          当前可用积分：{{ formatPoints(wallet?.points) }}
        </p>
        <p class="muted action-note">
          <template v-if="actionModal === 'recharge'">
            提交后进入管理员审核，审核通过后积分到账。
          </template>
          <template v-else-if="actionModal === 'withdraw'">
            提交后进入管理员审核，审核通过后扣减积分；需要支付密码。
          </template>
          <template v-else>
            转赠：按用户ID或邮箱转给状态正常的注册用户，双方都会生成流水；不能转给自己。
          </template>
        </p>
        <div class="form-actions">
          <button class="btn btn-ghost" type="button" :disabled="actionSaving" @click="closeAction">
            取消
          </button>
          <button class="btn" type="submit" :disabled="actionSaving">
            {{ actionSubmitLabel }}
          </button>
        </div>
      </form>
    </AdminModal>

    <AdminModal
      v-if="giftModalOpen"
      title="使用星球碎片赠送体验计划"
      @close="closeGiftModal"
    >
      <div v-if="giftLoading" class="loading">加载中...</div>
      <form v-else @submit.prevent="submitGift">
        <p class="muted gift-tip">
          每次消耗 {{ giftOptions.cost }} 个星球碎片，只能赠送给已完成身份认证的直推下级。赠送后对方持有选中的体验计划，不扣除对方积分，也不额外赠送碎片。
        </p>
        <div class="field">
          <label for="fragment-recipient">直推下级</label>
          <select
            id="fragment-recipient"
            v-model="giftForm.recipient_uid"
            class="input"
            :disabled="!verifiedGiftRecipients.length"
          >
            <option value="">请选择直推下级</option>
            <option
              v-for="recipient in giftOptions.recipients"
              :key="recipient.uid"
              :value="recipient.uid"
              :disabled="!recipient.identity_verified"
            >
              {{ recipient.nickname }}（ID {{ recipient.uid }} · {{ maskEmail(recipient.email) }}）{{ recipient.identity_verified ? '' : ' · 未认证，不可赠送' }}
            </option>
          </select>
          <span v-if="!giftOptions.recipients.length" class="field-help">
            暂无直推下级，先邀请好友注册。
          </span>
          <span v-else-if="!verifiedGiftRecipients.length" class="field-help">
            直推下级都还未完成身份认证，对方完成认证后才能赠送体验计划。
          </span>
          <span v-else class="field-help">
            仅已完成身份认证的直推下级可以接收体验计划。
          </span>
        </div>
        <div class="field">
          <label for="fragment-plan">体验计划</label>
          <select
            id="fragment-plan"
            v-model="giftForm.task_id"
            class="input"
            :disabled="!giftOptions.plans.length"
          >
            <option value="">请选择体验计划</option>
            <option
              v-for="plan in giftOptions.plans"
              :key="plan.id"
              :value="plan.id"
            >
              {{ plan.title }}（{{ plan.cycle_days }} 天 / 单份 {{ formatPoints(plan.unit_points) }} 积分 / 最少 {{ plan.min_units }} 份）
            </option>
          </select>
          <span v-if="!giftOptions.plans.length" class="field-help">
            暂无上架的体验计划。
          </span>
        </div>
        <p class="muted action-balance">
          当前星球碎片 {{ wallet?.fragments ?? 0 }}；赠送后剩余
          {{ Math.max(0, Number(wallet?.fragments || 0) - Number(giftOptions.cost || 1)) }}
        </p>
        <div class="form-actions">
          <button
            class="btn btn-ghost"
            type="button"
            :disabled="giftSaving"
            @click="closeGiftModal"
          >
            取消
          </button>
          <button
            class="btn"
            type="submit"
            :disabled="giftSaving || !giftForm.recipient_uid || !giftForm.task_id"
          >
            {{ giftSaving ? '赠送中...' : `确认赠送（消耗 ${giftOptions.cost || 1} 碎片）` }}
          </button>
        </div>
      </form>
    </AdminModal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  getFragmentGiftOptions,
  getWallet,
  getWalletRequests,
  getWalletTransactions,
  giftExperiencePlan,
  rechargeWallet,
  transferWallet,
  withdrawWallet
} from '../api'
import AdminModal from '../components/AdminModal.vue'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { useUserStore } from '../stores/user'
import { copyText } from '../utils/clipboard'
import { formatDate, formatPoints, kindIcon, kindLabel, maskEmail } from '../utils/format'
import { isValidEmail } from '../utils/email'
import { ensureIdentity } from '../utils/identity'
import { showToast } from '../utils/toast'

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
const actionSaving = ref(false)
const actionForm = reactive({ amount: '', target: '', remark: '', pay_password: '' })
const proofPreview = ref('')
const proofInput = ref(null)
const giftModalOpen = ref(false)
const giftLoading = ref(false)
const giftSaving = ref(false)
const giftOptions = reactive({ cost: 1, fragments: 0, recipients: [], plans: [] })
const giftForm = reactive({ recipient_uid: '', task_id: '' })
const quickAmounts = [100, 500, 1000, 5000]
const MIN_RECHARGE_AMOUNT = 0.01
const MIN_WITHDRAW_TRANSFER_AMOUNT = 1
const hasPayPassword = computed(() => Boolean(userStore.user?.has_pay_password))
const identityVerified = computed(() => Boolean(userStore.user?.identity_verified))
const verifiedGiftRecipients = computed(() =>
  (giftOptions.recipients || []).filter((recipient) => recipient.identity_verified)
)
const availableToWithdraw = computed(() =>
  Math.max(0, Number(wallet.value?.points || 0) - Number(wallet.value?.pending_withdraw || 0))
)

const actionTitle = computed(
  () =>
    ({
      recharge: '充值申请',
      withdraw: '提现申请',
      transfer: '转赠'
    })[actionModal.value] || ''
)
const amountLabel = computed(
  () =>
    ({
      recharge: '充值积分',
      withdraw: '提现积分',
      transfer: '转赠积分'
    })[actionModal.value] || '积分数量'
)
const actionSubmitLabel = computed(() => {
  if (actionSaving.value) return '处理中...'
  return (
    {
      recharge: '提交充值申请',
      withdraw: '提交提现申请',
      transfer: '确认转赠'
    }[actionModal.value] || '确认'
  )
})

function openAction(type) {
  if (!ensureIdentity(userStore, router)) return
  if (type !== 'recharge' && !hasPayPassword.value) {
    showToast('请先设置支付密码', 'error')
    router.push('/settings')
    return
  }
  actionForm.amount = ''
  actionForm.target = ''
  actionForm.remark = ''
  actionForm.pay_password = ''
  proofPreview.value = ''
  actionModal.value = type
}

function closeAction() {
  if (actionSaving.value) return
  actionModal.value = ''
}

function setQuickAmount(value) {
  actionForm.amount = String(value)
}

function fillAll() {
  actionForm.amount = String(availableToWithdraw.value)
}

function pickProof() {
  proofInput.value?.click()
}

function clearProof() {
  proofPreview.value = ''
}

function onProofChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    showToast('仅支持 JPG / PNG / WebP 图片', 'error')
    return
  }
  if (file.size > 5 * 1024 * 1024) {
    showToast('图片不能超过 5MB', 'error')
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    const img = new Image()
    img.onload = () => {
      const canvas = document.createElement('canvas')
      const maxSide = 1200
      const scale = Math.min(1, maxSide / Math.max(img.width, img.height))
      canvas.width = Math.max(1, Math.round(img.width * scale))
      canvas.height = Math.max(1, Math.round(img.height * scale))
      const ctx = canvas.getContext('2d')
      if (!ctx) {
        showToast('图片处理失败', 'error')
        return
      }
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      proofPreview.value = canvas.toDataURL('image/jpeg', 0.85)
    }
    img.onerror = () => showToast('图片读取失败', 'error')
    img.src = reader.result
  }
  reader.onerror = () => showToast('图片读取失败', 'error')
  reader.readAsDataURL(file)
}

async function copyRechargePrompt() {
  const text = wallet.value?.recharge_prompt
  if (!text) return
  const ok = await copyText(text)
  showToast(
    ok ? '充值提示已复制' : '复制失败，请手动复制',
    ok ? 'success' : 'error'
  )
}

function requestStatusLabel(status) {
  return {
    pending: '审核中',
    approved: '已通过',
    rejected: '已拒绝'
  }[status] || status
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

async function submitAction() {
  if (actionSaving.value) return
  const type = actionModal.value
  const amountText = String(actionForm.amount).trim()
  const amount = Number(amountText)
  if (!amountText || !Number.isFinite(amount) || amount <= 0) {
    showToast('请输入大于 0 的积分', 'error')
    return
  }
  if (!/^\d+(\.\d{1,2})?$/.test(amountText)) {
    showToast('积分最多保留两位小数', 'error')
    return
  }
  if (type === 'withdraw' && amount < MIN_WITHDRAW_TRANSFER_AMOUNT) {
    showToast('提现至少 1 个积分', 'error')
    return
  }
  if (type === 'transfer' && amount < MIN_WITHDRAW_TRANSFER_AMOUNT) {
    showToast('转赠至少 1 个积分', 'error')
    return
  }
  if (amount > 1_000_000) {
    showToast('单次操作最多 1,000,000 积分', 'error')
    return
  }
  if (type === 'withdraw' && amount > availableToWithdraw.value) {
    showToast('可用积分不足（含审核中的提现）', 'error')
    return
  }
  const target = actionForm.target.trim()
  if (type === 'transfer') {
    if (!target) {
      showToast('请输入对方用户ID或邮箱', 'error')
      return
    }
    if (!isValidEmail(target) && !/^\d{6,}$/.test(target)) {
      showToast('请输入正确的用户ID或邮箱', 'error')
      return
    }
  }
  if (type !== 'recharge' && !/^\d{6}$/.test(actionForm.pay_password)) {
    showToast('请输入 6 位支付密码', 'error')
    return
  }
  if (type === 'recharge' && !proofPreview.value) {
    showToast('请上传充值凭证图片', 'error')
    return
  }

  actionSaving.value = true
  try {
    if (type === 'recharge') {
      await rechargeWallet({ amount, proof_image: proofPreview.value })
      showToast('充值申请已提交，等待管理员审核', 'success')
    } else if (type === 'withdraw') {
      await withdrawWallet({
        amount,
        pay_password: actionForm.pay_password,
        remark: actionForm.remark.trim() || undefined
      })
      showToast('提现申请已提交，等待管理员审核', 'success')
    } else {
      const payload = {
        amount,
        remark: actionForm.remark || undefined,
        pay_password: actionForm.pay_password
      }
      if (target.includes('@')) payload.email = target.toLowerCase()
      else payload.uid = target
      const result = await transferWallet(payload)
      showToast(`已转赠 ${formatPoints(amount)} 积分给 ${result.recipient.nickname}`, 'success')
    }
    actionModal.value = ''
    proofPreview.value = ''
    filter.value = ''
    await Promise.all([loadWallet(), loadTransactions(true), loadRequests(true)])
  } catch {
    // 拦截器已提示
  } finally {
    actionSaving.value = false
  }
}

async function openGiftModal() {
  if (!ensureIdentity(userStore, router)) return
  if (Number(wallet.value?.fragments || 0) < 1) {
    showToast('星球碎片不足', 'error')
    return
  }
  giftForm.recipient_uid = ''
  giftForm.task_id = ''
  Object.assign(giftOptions, {
    cost: 1,
    fragments: Number(wallet.value?.fragments || 0),
    recipients: [],
    plans: []
  })
  giftModalOpen.value = true
  giftLoading.value = true
  try {
    const data = await getFragmentGiftOptions()
    Object.assign(giftOptions, data)
    if (data.recipients?.length) giftForm.recipient_uid = data.recipients[0].uid
    if (data.plans?.length) giftForm.task_id = data.plans[0].id
  } catch {
    // 拦截器已提示
  } finally {
    giftLoading.value = false
  }
}

function closeGiftModal() {
  if (giftSaving.value) return
  giftModalOpen.value = false
}

async function submitGift() {
  if (giftSaving.value) return
  if (!giftForm.recipient_uid || !giftForm.task_id) {
    showToast('请选择直推下级和体验计划', 'error')
    return
  }
  const recipient = (giftOptions.recipients || []).find(
    (item) => item.uid === giftForm.recipient_uid
  )
  if (!recipient || !recipient.identity_verified) {
    showToast('对方尚未完成身份认证，无法接收体验计划', 'error')
    return
  }
  giftSaving.value = true
  try {
    const result = await giftExperiencePlan({
      recipient_uid: giftForm.recipient_uid,
      task_id: Number(giftForm.task_id)
    })
    showToast(`已向 ${result.recipient.nickname} 赠送体验计划`, 'success')
    if (userStore.user) userStore.user.fragments = result.fragments
    giftModalOpen.value = false
    await loadWallet()
  } catch {
    // 拦截器已提示
  } finally {
    giftSaving.value = false
  }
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

.gift-tip {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.6;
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

.quick-amounts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.quick-amounts .chip {
  padding: 5px 10px;
  font-size: 12px;
}

.action-balance {
  margin: 12px 0 0;
  font-size: 12px;
}

.action-note {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.6;
}

.recharge-prompt {
  margin-bottom: 12px;
  padding: 10px 12px;
  border: 1px dashed var(--primary);
  border-radius: 12px;
  background: var(--primary-soft);
  cursor: pointer;
  user-select: none;
}

.recharge-prompt:active {
  opacity: 0.85;
}

.recharge-prompt-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}

.copy-badge {
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--primary);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.recharge-prompt p {
  margin: 0;
  color: var(--text);
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.required-mark {
  color: #e5484d;
}

.proof-picker {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.proof-preview {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 92px;
  height: 92px;
  padding: 0;
  overflow: hidden;
  border: 1px dashed var(--border);
  border-radius: 14px;
  background: var(--bg);
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
  cursor: pointer;
}

.proof-preview img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.proof-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}

.proof-button {
  width: auto;
  min-height: 34px;
  padding: 6px 12px;
  font-size: 12px;
}

.link-button {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--primary);
  font-size: 12px;
  cursor: pointer;
}

.file-input {
  display: none;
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
