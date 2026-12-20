<template>
  <div>
    <form class="admin-search" @submit.prevent="search">
      <input
        v-model.trim="keywordInput"
        class="input"
        placeholder="按用户ID、邮箱或昵称搜索"
      />
      <button class="btn btn-small" type="submit">搜索</button>
    </form>

    <div class="section-head">
      <h2>用户</h2>
      <span class="muted">共 {{ total }} 人</span>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>

    <template v-else>
      <div v-for="user in list" :key="user.id" class="card user-card">
        <div class="user-head">
          <div class="user-avatar">
            <img v-if="user.avatar" :src="user.avatar" alt="" />
            <span v-else>{{ user.nickname.slice(0, 1) }}</span>
          </div>
          <div class="grow">
            <h3 class="user-name">{{ user.nickname }}</h3>
            <p class="muted user-phone">用户ID {{ user.uid }} · {{ user.email }}</p>
          </div>
          <div class="user-badges">
            <span class="level-pill" :class="levelClass(user.level)">
              {{ levelLabel(user.level) }}
            </span>
            <span v-if="user.is_admin" class="tag">管理员</span>
            <span v-if="user.identity_verified" class="tag verified-tag">已认证</span>
            <span v-if="user.status === 0" class="tag disabled-tag">已禁用</span>
          </div>
        </div>

        <div class="user-points">
          <div>
            <span>当前积分</span>
            <strong>{{ formatPoints(user.points) }}</strong>
          </div>
          <div>
            <span>星球碎片</span>
            <strong>{{ user.fragments || 0 }}</strong>
          </div>
          <div>
            <span>累计任务收益</span>
            <strong>{{ formatPoints(user.total_reward) }}</strong>
          </div>
          <div>
            <span>直推人数</span>
            <strong>{{ user.direct_count }}</strong>
          </div>
          <div>
            <span>团队总人数</span>
            <strong>{{ user.team_count }}</strong>
          </div>
        </div>

        <div class="invite-info">
          <div>
            <span>邀请码</span>
            <strong>{{ user.invite_code || '未生成' }}</strong>
          </div>
          <div>
            <span>邀请人</span>
            <strong v-if="user.inviter">
              {{ user.inviter.nickname }}（ID {{ user.inviter.uid }}）
            </strong>
            <strong v-else>—</strong>
          </div>
          <div>
            <span>身份认证</span>
            <strong v-if="user.identity_verified">
              {{ user.identity_name }}（{{ user.identity_number_masked }}）
            </strong>
            <strong v-else>未认证</strong>
          </div>
        </div>

        <div class="user-level-row">
          <label class="muted" :for="`user-level-${user.id}`">用户等级</label>
          <select
            :id="`user-level-${user.id}`"
            class="input level-select"
            :value="user.level"
            :disabled="levelWorkingId === user.id"
            @change="changeLevel(user, $event)"
          >
            <option v-for="option in USER_LEVELS" :key="option.value" :value="option.value">
              {{ option.label }}
            </option>
          </select>
        </div>

        <div class="user-actions">
          <button class="btn btn-ghost btn-small" type="button" @click="openTeam(user)">
            查看团队
          </button>
          <button class="btn btn-ghost btn-small" type="button" @click="openPoints(user)">
            调整积分
          </button>
          <button
            v-if="user.identity_verified"
            class="btn btn-ghost btn-small revoke-button"
            type="button"
            @click="openRevoke(user)"
          >
            撤销认证
          </button>
          <button
            v-if="!user.is_admin"
            class="btn btn-plain btn-small"
            type="button"
            :disabled="workingId === user.id"
            @click="user.status === 1 ? openDisable(user) : toggleStatus(user)"
          >
            {{ workingId === user.id ? '处理中...' : user.status === 1 ? '禁用' : '启用' }}
          </button>
        </div>
      </div>

      <EmptyState v-if="!list.length" icon="👥" text="没有找到用户" />
      <button
        v-if="page < pages"
        class="btn btn-ghost more-button"
        type="button"
        :disabled="loading"
        @click="loadMore"
      >
        {{ loading ? '加载中...' : `加载更多（已显示 ${list.length}/${total}）` }}
      </button>
    </template>

    <AdminModal
      v-if="selectedUser"
      :title="`调整积分 · ${selectedUser.nickname}`"
      @close="selectedUser = null"
    >
      <form @submit.prevent="submitPoints">
        <div class="field">
          <label for="admin-points-amount">调整数量</label>
          <input
            id="admin-points-amount"
            v-model="pointsForm.amount"
            class="input"
            type="number"
            step="0.01"
            placeholder="正数增加，负数扣减"
          />
          <span class="field-help">支持最多两位小数；调整会记录到用户积分流水，备注可留空。</span>
        </div>
        <div class="field">
          <label for="admin-points-remark">备注</label>
          <input
            id="admin-points-remark"
            v-model.trim="pointsForm.remark"
            class="input"
            maxlength="200"
            placeholder="例如：活动奖励 / 手动修正"
          />
        </div>
        <div class="form-actions">
          <button class="btn btn-ghost" type="button" @click="selectedUser = null">取消</button>
          <button class="btn" type="submit" :disabled="saving">
            {{ saving ? '提交中...' : '确认调整' }}
          </button>
        </div>
      </form>
    </AdminModal>

    <AdminModal
      v-if="disableTarget"
      :title="`禁用用户 · ${disableTarget.nickname}`"
      @close="closeDisable"
    >
      <p class="muted revoke-tip">
        禁用后该用户将无法登录；其运行中的计划会立即停止产出，未到期的收益会被取消且不会恢复（已入账收益不追回）。碎片赠送的体验计划会把碎片退回上级。之后重新启用账号也不会恢复已停止的计划，需要用户重新认购。
      </p>
      <div class="form-actions">
        <button class="btn btn-ghost" type="button" :disabled="workingId === disableTarget.id" @click="closeDisable">
          取消
        </button>
        <button class="btn" type="button" :disabled="workingId === disableTarget.id" @click="submitDisable">
          {{ workingId === disableTarget.id ? '处理中...' : '确认禁用' }}
        </button>
      </div>
    </AdminModal>

    <AdminModal
      v-if="revokeTarget"
      :title="`撤销实名认证 · ${revokeTarget.nickname}`"
      @close="closeRevoke"
    >
      <p class="muted revoke-tip">
        撤销后该用户会变为“未认证”，姓名和脱敏证件号会被清空；需要重新到“个人资料与安全”提交认证，才能继续认购、兑换、充值、提现和转赠。该用户收到的体验计划赠送订单也会被撤销，赠送的星球碎片退回上级。
      </p>
      <div class="form-actions">
        <button class="btn btn-ghost" type="button" :disabled="revoking" @click="closeRevoke">
          取消
        </button>
        <button class="btn" type="button" :disabled="revoking" @click="submitRevoke">
          {{ revoking ? '处理中...' : '确认撤销' }}
        </button>
      </div>
    </AdminModal>

    <AdminModal
      v-if="teamUser"
      :title="`团队成员 · ${teamUser.nickname}`"
      @close="closeTeam"
    >
      <div v-if="teamLoading" class="loading">加载中...</div>
      <template v-else-if="teamData">
        <div class="team-summary">
          <span>直推 <strong>{{ teamData.direct_count }}</strong></span>
          <span>团队 <strong>{{ teamData.team_count }}</strong></span>
        </div>
        <div v-for="member in teamData.members" :key="member.id" class="team-member">
          <div class="team-avatar">
            <img v-if="member.avatar" :src="member.avatar" alt="" />
            <template v-else>{{ member.nickname.slice(0, 1) }}</template>
          </div>
          <div class="grow">
            <div class="team-member-head">
              <strong>{{ member.nickname }}</strong>
              <span class="level-pill" :class="levelClass(member.level)">
                {{ levelLabel(member.level) }}
              </span>
              <span class="tag team-level" :class="{ indirect: member.team_level > 1 }">
                {{ member.team_level === 1 ? '直推' : `间接 · 第${member.team_level}层` }}
              </span>
            </div>
            <div class="muted team-line">
              ID {{ member.uid }} · {{ member.email }} · 积分 {{ formatPoints(member.points) }} ·
              {{ member.status === 1 ? '正常' : '已禁用' }}
            </div>
            <div class="muted team-line">
              加入 {{ formatDate(member.created_at) }}
              <template v-if="member.team_level > 1 && member.parent_nickname">
                · 上级 {{ member.parent_nickname }}
              </template>
            </div>
          </div>
        </div>
        <EmptyState
          v-if="!teamData.members.length"
          icon="👥"
          text="该用户暂无团队成员"
        />
      </template>
      <EmptyState v-else icon="👥" text="团队成员加载失败" />
    </AdminModal>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import {
  adjustAdminUserPoints,
  getAdminUsers,
  getAdminUserTeam,
  revokeAdminUserIdentity,
  updateAdminUserLevel,
  updateAdminUserStatus
} from '../../api'
import AdminModal from '../../components/AdminModal.vue'
import EmptyState from '../../components/EmptyState.vue'
import { formatDate, formatPoints } from '../../utils/format'
import { USER_LEVELS, levelClass, levelLabel } from '../../utils/levels'
import { showToast } from '../../utils/toast'

const list = ref([])
const total = ref(0)
const page = ref(1)
const pages = ref(0)
const keywordInput = ref('')
const keyword = ref('')
const loading = ref(false)
const workingId = ref(null)
const selectedUser = ref(null)
const saving = ref(false)
const pointsForm = reactive({ amount: '', remark: '' })
const teamUser = ref(null)
const teamData = ref(null)
const teamLoading = ref(false)
const levelWorkingId = ref(null)
const revokeTarget = ref(null)
const revoking = ref(false)
const disableTarget = ref(null)

async function load(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    list.value = []
  }
  try {
    const data = await getAdminUsers({
      page: page.value,
      size: 50,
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

function search() {
  keyword.value = keywordInput.value
  load(true)
}

function loadMore() {
  if (loading.value || page.value >= pages.value) return
  page.value += 1
  load()
}

function openPoints(user) {
  selectedUser.value = user
  pointsForm.amount = ''
  pointsForm.remark = ''
}

async function openTeam(user) {
  teamUser.value = user
  teamData.value = null
  teamLoading.value = true
  try {
    teamData.value = await getAdminUserTeam(user.id)
  } catch {
    // 拦截器已提示
  } finally {
    teamLoading.value = false
  }
}

function closeTeam() {
  teamUser.value = null
  teamData.value = null
}

async function changeLevel(user, event) {
  const nextLevel = event.target.value
  const previousLevel = user.level
  if (nextLevel === previousLevel) return
  levelWorkingId.value = user.id
  try {
    const updated = await updateAdminUserLevel(user.id, { level: nextLevel })
    user.level = updated.level
    showToast(`已将 ${user.nickname} 设为${levelLabel(updated.level)}`, 'success')
  } catch {
    event.target.value = previousLevel
  } finally {
    levelWorkingId.value = null
  }
}

async function submitPoints() {
  const amountText = String(pointsForm.amount).trim()
  const amount = Number(amountText)
  if (!amountText || !Number.isFinite(amount) || amount === 0) {
    showToast('请输入非零积分', 'error')
    return
  }
  if (!/^-?\d+(\.\d{1,2})?$/.test(amountText)) {
    showToast('积分最多保留两位小数', 'error')
    return
  }
  saving.value = true
  try {
    const target = selectedUser.value
    const updated = await adjustAdminUserPoints(target.id, {
      amount,
      remark: pointsForm.remark || undefined
    })
    Object.assign(target, updated)
    showToast('积分已调整', 'success')
    selectedUser.value = null
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function toggleStatus(user) {
  if (workingId.value) return
  workingId.value = user.id
  try {
    const updated = await updateAdminUserStatus(user.id, { status: 1 })
    user.status = updated.status
    showToast('用户已启用', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    workingId.value = null
  }
}

function openDisable(user) {
  if (workingId.value) return
  disableTarget.value = user
}

function closeDisable() {
  if (workingId.value) return
  disableTarget.value = null
}

async function submitDisable() {
  if (workingId.value || !disableTarget.value) return
  const target = disableTarget.value
  workingId.value = target.id
  try {
    const updated = await updateAdminUserStatus(target.id, { status: 0 })
    target.status = updated.status
    const stopped = Number(updated.stopped_orders || 0)
    showToast(
      stopped > 0 ? `用户已禁用，并停止 ${stopped} 个运行中的计划` : '用户已禁用',
      'success'
    )
    disableTarget.value = null
  } catch {
    // 拦截器已提示
  } finally {
    workingId.value = null
  }
}

function openRevoke(user) {
  revokeTarget.value = user
}

function closeRevoke() {
  if (revoking.value) return
  revokeTarget.value = null
}

async function submitRevoke() {
  if (revoking.value || !revokeTarget.value) return
  const target = revokeTarget.value
  revoking.value = true
  try {
    const updated = await revokeAdminUserIdentity(target.id)
    Object.assign(target, updated)
    const revokedOrders = Number(updated.revoked_gift_orders || 0)
    const suffix = revokedOrders > 0 ? `，并撤销 ${revokedOrders} 个体验计划赠送订单` : ''
    showToast(`已撤销 ${target.nickname} 的实名认证${suffix}`, 'success')
    revokeTarget.value = null
  } catch {
    // 拦截器已提示
  } finally {
    revoking.value = false
  }
}

onMounted(() => load(true))
</script>

<style scoped>
.admin-search {
  display: flex;
  gap: 8px;
  margin-bottom: 6px;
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

.user-card {
  margin-bottom: 12px;
  padding: 14px;
}

.user-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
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
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.user-name {
  margin: 0 0 3px;
  font-size: 16px;
}

.user-phone {
  margin: 0;
  font-size: 12px;
}

.user-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.disabled-tag {
  background: #f1f3f7;
  color: var(--muted);
}

.verified-tag {
  background: #e6f7f0;
  color: #0f9d76;
}

.user-points {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 16px;
  margin: 12px 0;
}

.user-points div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.user-points span {
  color: var(--muted);
  font-size: 11px;
}

.user-points strong {
  font-size: 15px;
}

.invite-info {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
  margin: 0 0 12px;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--bg);
  font-size: 11px;
}

.invite-info div {
  display: flex;
  align-items: center;
  gap: 4px;
}

.invite-info span {
  color: var(--muted);
}

.invite-info strong {
  font-weight: 600;
}

.user-level-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 12px;
}

.user-level-row .muted {
  flex: 0 0 auto;
  font-size: 12px;
}

.level-select {
  flex: 1;
  min-height: 36px;
  padding: 6px 10px;
  font-size: 13px;
}

.user-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.revoke-button {
  color: #c0392b;
  border-color: rgba(192, 57, 43, 0.28);
}

.revoke-tip {
  margin: 0;
  line-height: 1.7;
}

.more-button {
  margin: 10px 0 12px;
}

.team-summary {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  padding: 12px;
  border-radius: 12px;
  background: var(--primary-soft);
  font-size: 13px;
}

.team-summary strong {
  margin-left: 4px;
  font-size: 16px;
}

.team-member {
  display: flex;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border);
}

.team-member:last-child {
  border-bottom: 0;
}

.team-avatar {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 34px;
  height: 34px;
  overflow: hidden;
  border-radius: 50%;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 14px;
  font-weight: 700;
}

.team-avatar img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.team-member-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 14px;
}

.team-level {
  padding: 1px 6px;
  font-size: 10px;
}

.team-level.indirect {
  background: #f1f3f7;
  color: var(--muted);
}

.team-line {
  margin-top: 3px;
  font-size: 11px;
  line-height: 1.5;
}
</style>
