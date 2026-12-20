<template>
  <AdminModal :title="`团队成员 · ${user.nickname}`" @close="$emit('close')">
    <div v-if="loading" class="loading">加载中...</div>
    <template v-else-if="data">
      <div class="team-summary">
        <span>直推 <strong>{{ data.direct_count }}</strong></span>
        <span>团队 <strong>{{ data.team_count }}</strong></span>
      </div>
      <div v-for="member in data.members" :key="member.id" class="team-member">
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
        v-if="!data.members.length"
        icon="👥"
        text="该用户暂无团队成员"
      />
    </template>
    <EmptyState v-else icon="👥" text="团队成员加载失败" />
  </AdminModal>
</template>

<script setup>
import AdminModal from '../AdminModal.vue'
import EmptyState from '../EmptyState.vue'
import { formatDate, formatPoints } from '../../utils/format'
import { levelClass, levelLabel } from '../../utils/levels'

defineProps({
  user: { type: Object, required: true },
  loading: { type: Boolean, default: false },
  data: { type: Object, default: null }
})
defineEmits(['close'])
</script>

<style scoped>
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
