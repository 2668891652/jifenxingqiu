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
      <AdminUserCard
        v-for="user in list"
        :key="user.id"
        :user="user"
        :working-id="workingId"
        :level-working-id="levelWorkingId"
        @open-team="openTeam"
        @open-points="openPoints"
        @open-revoke="openRevoke"
        @open-disable="openDisable"
        @toggle-status="toggleStatus"
        @change-level="changeLevel"
      />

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

    <AdminUserPointsModal
      v-if="selectedUser"
      :user="selectedUser"
      :saving="saving"
      @close="selectedUser = null"
      @submit="submitPoints"
    />

    <AdminUserDisableModal
      v-if="disableTarget"
      :user="disableTarget"
      :busy="workingId === disableTarget.id"
      @close="closeDisable"
      @confirm="submitDisable"
    />

    <AdminUserRevokeModal
      v-if="revokeTarget"
      :user="revokeTarget"
      :busy="revoking"
      @close="closeRevoke"
      @confirm="submitRevoke"
    />

    <AdminUserTeamModal
      v-if="teamUser"
      :user="teamUser"
      :loading="teamLoading"
      :data="teamData"
      @close="closeTeam"
    />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import {
  adjustAdminUserPoints,
  getAdminUsers,
  getAdminUserTeam,
  revokeAdminUserIdentity,
  updateAdminUserLevel,
  updateAdminUserStatus
} from '../../api'
import AdminUserCard from '../../components/admin/AdminUserCard.vue'
import AdminUserDisableModal from '../../components/admin/AdminUserDisableModal.vue'
import AdminUserPointsModal from '../../components/admin/AdminUserPointsModal.vue'
import AdminUserRevokeModal from '../../components/admin/AdminUserRevokeModal.vue'
import AdminUserTeamModal from '../../components/admin/AdminUserTeamModal.vue'
import EmptyState from '../../components/EmptyState.vue'
import { levelLabel } from '../../utils/levels'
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

async function submitPoints({ amount, remark }) {
  saving.value = true
  try {
    const target = selectedUser.value
    const updated = await adjustAdminUserPoints(target.id, {
      amount,
      remark: remark || undefined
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

.more-button {
  margin: 10px 0 12px;
}
</style>
