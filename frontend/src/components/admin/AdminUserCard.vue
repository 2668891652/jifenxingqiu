<template>
  <div class="card user-card">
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
        @change="$emit('change-level', user, $event)"
      >
        <option v-for="option in USER_LEVELS" :key="option.value" :value="option.value">
          {{ option.label }}
        </option>
      </select>
    </div>

    <div class="user-actions">
      <button class="btn btn-ghost btn-small" type="button" @click="$emit('open-team', user)">
        查看团队
      </button>
      <button class="btn btn-ghost btn-small" type="button" @click="$emit('open-points', user)">
        调整积分
      </button>
      <button
        v-if="user.identity_verified"
        class="btn btn-ghost btn-small revoke-button"
        type="button"
        @click="$emit('open-revoke', user)"
      >
        撤销认证
      </button>
      <button
        v-if="!user.is_admin"
        class="btn btn-plain btn-small"
        type="button"
        :disabled="workingId === user.id"
        @click="user.status === 1 ? $emit('open-disable', user) : $emit('toggle-status', user)"
      >
        {{ workingId === user.id ? '处理中...' : user.status === 1 ? '禁用' : '启用' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { formatPoints } from '../../utils/format'
import { USER_LEVELS, levelClass, levelLabel } from '../../utils/levels'

defineProps({
  user: { type: Object, required: true },
  workingId: { type: [Number, String], default: null },
  levelWorkingId: { type: [Number, String], default: null }
})
defineEmits([
  'open-team',
  'open-points',
  'open-revoke',
  'open-disable',
  'toggle-status',
  'change-level'
])
</script>

<style scoped>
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
</style>
