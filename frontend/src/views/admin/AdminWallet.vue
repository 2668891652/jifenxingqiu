<template>
  <div>
    <div class="section-head">
      <h2>充值提现审核</h2>
      <span class="muted">共 {{ total }} 条</span>
    </div>

    <div class="card prompt-card">
      <div class="prompt-head">
        <div>
          <h3>充值提示</h3>
          <p class="muted">用户在充值弹窗里会看到这段文字，点击提示即可复制。</p>
        </div>
        <span class="muted">{{ promptDraft.length }}/1000</span>
      </div>
      <textarea
        v-model="promptDraft"
        class="input textarea"
        rows="3"
        maxlength="1000"
        placeholder="例如：请转账到支付宝 xxx，并备注你的注册邮箱；管理员确认后到账。"
      />
      <div class="prompt-actions">
        <button
          class="btn btn-small"
          type="button"
          :disabled="promptSaving"
          @click="savePrompt"
        >
          {{ promptSaving ? '保存中...' : '保存充值提示' }}
        </button>
      </div>
    </div>

    <div class="card filter-card">
      <div class="filter-row">
        <span class="muted filter-label">状态</span>
        <div class="chip-row compact-chips">
          <button
            v-for="tab in statusTabs"
            :key="tab.value"
            class="chip"
            :class="{ active: statusFilter === tab.value }"
            type="button"
            @click="selectStatus(tab.value)"
          >
            {{ tab.label }}
          </button>
        </div>
      </div>
      <div class="filter-row">
        <span class="muted filter-label">类型</span>
        <div class="chip-row compact-chips">
          <button
            v-for="tab in kindTabs"
            :key="tab.value"
            class="chip"
            :class="{ active: kindFilter === tab.value }"
            type="button"
            @click="selectKind(tab.value)"
          >
            {{ tab.label }}
          </button>
        </div>
      </div>
      <form class="admin-search" @submit.prevent="search">
        <input
          v-model.trim="keywordInput"
          class="input"
          placeholder="搜索用户昵称、邮箱或用户ID"
        />
        <button class="btn" type="submit">搜索</button>
      </form>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>

    <div v-for="req in list" :key="req.id" class="card request-card">
      <div class="request-head">
        <div class="user-avatar">
          <img v-if="req.user?.avatar" :src="req.user.avatar" alt="" />
          <span v-else>{{ (req.user?.nickname || '?').slice(0, 1) }}</span>
        </div>
        <div class="grow">
          <div class="request-title">
            <strong>{{ req.user?.nickname || '未知用户' }}</strong>
            <span class="tag request-kind" :class="req.kind">
              {{ req.kind === 'recharge' ? '充值' : '提现' }}
            </span>
            <span class="tag request-status" :class="req.status">
              {{ statusLabel(req.status) }}
            </span>
            <span v-if="req.user?.status === 0" class="tag disabled-tag">已禁用</span>
          </div>
          <div class="muted request-meta">
            用户ID {{ req.user?.uid }} · {{ req.user?.email }} · 当前积分
            {{ formatPoints(req.user?.points) }}
          </div>
        </div>
        <div class="request-amount" :class="req.kind">
          {{ req.kind === 'recharge' ? '+' : '-' }}{{ formatPoints(req.amount) }}
        </div>
      </div>

      <div class="request-details">
        <span>申请时间 {{ formatDate(req.created_at, true) }}</span>
        <span v-if="req.reviewed_at">审核时间 {{ formatDate(req.reviewed_at, true) }}</span>
        <span v-if="req.reviewer">审核人 {{ req.reviewer.nickname }}</span>
      </div>
      <div v-if="req.kind === 'recharge' && req.proof_image" class="proof-block">
        <span class="muted proof-label">充值凭证（点击查看大图）</span>
        <button
          class="proof-thumb"
          type="button"
          @click="proofPreview = req.proof_image"
        >
          <img :src="req.proof_image" alt="充值凭证" />
        </button>
      </div>
      <div v-if="req.remark" class="request-remark">
        用户备注：{{ req.remark }}
      </div>
      <div v-if="req.status === 'rejected' && req.reject_reason" class="reject-reason">
        拒绝原因：{{ req.reject_reason }}
      </div>

      <div v-if="req.status === 'pending'" class="request-actions">
        <button
          class="btn btn-ghost btn-small"
          type="button"
          :disabled="workingId === req.id"
          @click="openReject(req)"
        >
          拒绝
        </button>
        <button
          class="btn btn-small"
          type="button"
          :disabled="workingId === req.id"
          @click="approve(req)"
        >
          {{ workingId === req.id ? '处理中...' : '通过' }}
        </button>
      </div>
    </div>

    <EmptyState v-if="!loading && !list.length" icon="🧾" text="暂无符合条件的申请" />

    <button
      v-if="page < pages"
      class="btn btn-ghost more-button"
      type="button"
      :disabled="loading"
      @click="loadMore"
    >
      {{ loading ? '加载中...' : `加载更多（已显示 ${list.length}/${total}）` }}
    </button>

    <AdminModal
      v-if="rejectTarget"
      :title="`拒绝申请 · ${rejectTarget.user?.nickname || ''}`"
      @close="closeReject"
    >
      <form @submit.prevent="submitReject">
        <div class="field">
          <label for="wallet-reject-reason">拒绝原因（选填）</label>
          <input
            id="wallet-reject-reason"
            v-model.trim="rejectReason"
            class="input"
            maxlength="200"
            placeholder="例如：信息有误"
          />
        </div>
        <p class="muted reject-tip">
          {{
            rejectTarget.kind === 'recharge'
              ? '拒绝后不会给用户增加积分。'
              : '拒绝后不会扣减用户积分。'
          }}
        </p>
        <div class="form-actions">
          <button class="btn btn-ghost" type="button" :disabled="rejecting" @click="closeReject">
            取消
          </button>
          <button class="btn" type="submit" :disabled="rejecting">
            {{ rejecting ? '提交中...' : '确认拒绝' }}
          </button>
        </div>
      </form>
    </AdminModal>

    <AdminModal v-if="proofPreview" title="充值凭证" @close="proofPreview = ''">
      <img :src="proofPreview" class="proof-full" alt="充值凭证" />
    </AdminModal>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import {
  approveAdminWalletRequest,
  getAdminRechargePrompt,
  getAdminWalletRequests,
  rejectAdminWalletRequest,
  updateAdminRechargePrompt
} from '../../api'
import AdminModal from '../../components/AdminModal.vue'
import EmptyState from '../../components/EmptyState.vue'
import { formatDate, formatPoints } from '../../utils/format'
import { showToast } from '../../utils/toast'

const statusTabs = [
  { value: 'pending', label: '待审核' },
  { value: 'approved', label: '已通过' },
  { value: 'rejected', label: '已拒绝' },
  { value: '', label: '全部' }
]
const kindTabs = [
  { value: '', label: '全部' },
  { value: 'recharge', label: '充值' },
  { value: 'withdraw', label: '提现' }
]

const list = ref([])
const total = ref(0)
const page = ref(1)
const pages = ref(0)
const statusFilter = ref('pending')
const kindFilter = ref('')
const keywordInput = ref('')
const keyword = ref('')
const loading = ref(false)
const workingId = ref(null)
const rejectTarget = ref(null)
const rejectReason = ref('')
const rejecting = ref(false)
const proofPreview = ref('')
const promptDraft = ref('')
const promptSaving = ref(false)

async function loadPrompt() {
  try {
    const data = await getAdminRechargePrompt()
    promptDraft.value = data.text || ''
  } catch {
    // 拦截器已提示
  }
}

async function savePrompt() {
  if (promptSaving.value) return
  promptSaving.value = true
  try {
    const data = await updateAdminRechargePrompt({
      text: promptDraft.value.trim()
    })
    promptDraft.value = data.text || ''
    showToast('充值提示已保存', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    promptSaving.value = false
  }
}

async function load(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    list.value = []
  }
  try {
    const data = await getAdminWalletRequests({
      page: page.value,
      size: 20,
      status: statusFilter.value || undefined,
      kind: kindFilter.value || undefined,
      keyword: keyword.value || undefined
    })
    list.value = reset ? data.list : [...list.value, ...data.list]
    total.value = data.total
    pages.value = data.pages
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

function selectStatus(value) {
  if (statusFilter.value === value) return
  statusFilter.value = value
  load(true)
}

function selectKind(value) {
  if (kindFilter.value === value) return
  kindFilter.value = value
  load(true)
}

function search() {
  keyword.value = keywordInput.value
  load(true)
}

function loadMore() {
  if (loading.value || page.value >= pages.value) return
  page.value += 1
  load()
}

function statusLabel(status) {
  return {
    pending: '审核中',
    approved: '已通过',
    rejected: '已拒绝'
  }[status] || status
}

async function approve(req) {
  if (workingId.value) return
  workingId.value = req.id
  try {
    await approveAdminWalletRequest(req.id)
    showToast(
      req.kind === 'recharge'
        ? `已通过 ${req.user?.nickname || '用户'} 的充值申请`
        : `已通过 ${req.user?.nickname || '用户'} 的提现申请`,
      'success'
    )
    await load(true)
  } catch {
    // 拦截器已提示
  } finally {
    workingId.value = null
  }
}

function openReject(req) {
  rejectTarget.value = req
  rejectReason.value = ''
}

function closeReject() {
  if (rejecting.value) return
  rejectTarget.value = null
  rejectReason.value = ''
}

async function submitReject() {
  if (rejecting.value || !rejectTarget.value) return
  rejecting.value = true
  try {
    await rejectAdminWalletRequest(rejectTarget.value.id, {
      reason: rejectReason.value || undefined
    })
    showToast('申请已拒绝', 'success')
    rejectTarget.value = null
    rejectReason.value = ''
    await load(true)
  } catch {
    // 拦截器已提示
  } finally {
    rejecting.value = false
  }
}

onMounted(() => {
  load(true)
  loadPrompt()
})
</script>

<style scoped>
.prompt-card {
  margin-bottom: 12px;
  padding: 14px;
}

.prompt-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
}

.prompt-head h3 {
  margin: 0 0 4px;
  font-size: 15px;
}

.prompt-head p {
  margin: 0;
  line-height: 1.5;
}

.prompt-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}

.prompt-actions .btn {
  width: auto;
  min-height: 36px;
  padding: 6px 14px;
  font-size: 12px;
}

.request-remark {
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--bg);
  color: var(--text);
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.proof-block {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  margin-top: 10px;
}

.proof-label {
  font-size: 11px;
}

.proof-thumb {
  width: 96px;
  height: 96px;
  padding: 0;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--bg);
  cursor: pointer;
}

.proof-thumb img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.proof-full {
  display: block;
  width: 100%;
  height: auto;
  border-radius: 12px;
}

.filter-card {
  margin-bottom: 12px;
  padding: 12px;
}

.filter-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.filter-label {
  flex: 0 0 auto;
  font-size: 12px;
}

.compact-chips {
  margin: 0;
}

.compact-chips .chip {
  padding: 5px 10px;
  font-size: 12px;
}

.admin-search {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.admin-search .input {
  flex: 1;
}

.admin-search .btn {
  flex: 0 0 auto;
  width: auto;
  min-height: 44px;
  padding: 8px 16px;
}

.request-card {
  margin-bottom: 10px;
  padding: 14px;
}

.request-head {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.user-avatar {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 40px;
  height: 40px;
  overflow: hidden;
  border-radius: 50%;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 15px;
  font-weight: 700;
}

.user-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.request-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.request-title strong {
  font-size: 15px;
}

.request-meta {
  margin-top: 3px;
  font-size: 11px;
}

.request-amount {
  flex: 0 0 auto;
  font-size: 15px;
  font-weight: 700;
  white-space: nowrap;
}

.request-amount.recharge {
  color: var(--primary);
}

.request-amount.withdraw {
  color: #d4380d;
}

.request-kind.recharge {
  background: var(--primary-soft);
  color: var(--primary);
}

.request-kind.withdraw {
  background: #fff1f0;
  color: #d4380d;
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

.disabled-tag {
  background: #f5f5f5;
  color: var(--muted);
}

.request-details {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 11px;
}

.reject-reason {
  margin-top: 6px;
  color: #d4380d;
  font-size: 12px;
}

.request-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 10px;
}

.btn-small {
  width: auto;
  min-height: 36px;
  padding: 6px 14px;
  font-size: 12px;
}

.more-button {
  margin: 10px 0 12px;
}

.reject-tip {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
}
</style>
