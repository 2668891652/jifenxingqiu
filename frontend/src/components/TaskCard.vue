<template>
  <RouterLink class="task-card card" :to="`/tasks/${task.id}`">
    <div class="task-card-top">
      <div class="task-cover">{{ task.cover }}</div>
      <div class="grow">
        <div class="task-title-row">
          <span class="tag">{{ task.tag }}</span>
          <span v-if="task.plan_type === 'trial'" class="tag">体验计划</span>
          <span v-if="(task.fragment_reward || 0) > 0" class="tag">
            赠碎片 {{ task.fragment_reward }}
          </span>
          <span v-if="task.remaining_units <= 0" class="sold-out">已售罄</span>
        </div>
        <h3>{{ task.title }}</h3>
        <p class="muted task-subtitle">{{ task.subtitle }}</p>
      </div>
    </div>

    <div class="task-stats">
      <div>
        <span>周期</span>
        <strong>{{ task.cycle_days }} 天</strong>
      </div>
      <div>
        <span>单份</span>
        <strong>{{ formatPoints(task.unit_points) }} 积分</strong>
      </div>
      <div>
        <span>总收益率</span>
        <strong>{{ formatRate(task.total_rate) }}</strong>
      </div>
      <div>
        <span>剩余</span>
        <strong>{{ task.remaining_units }}</strong>
      </div>
    </div>

    <div class="task-progress">
      <div class="progress-track">
        <span :style="{ width: `${progressWidth}%` }" />
      </div>
      <span class="muted progress-text">
        {{ task.sold_units }}/{{ task.total_units }} · {{ progressLabel }}
      </span>
    </div>
  </RouterLink>
</template>

<script setup>
import { computed } from 'vue'
import { formatPoints, formatRate } from '../utils/format'

const props = defineProps({
  task: { type: Object, required: true }
})

const rawPercent = computed(() => {
  const total = Number(props.task.total_units || 0)
  const sold = Number(props.task.sold_units || 0)
  const ratio = total > 0 ? sold / total : Number(props.task.progress || 0)
  return Math.min(100, Math.max(0, ratio * 100))
})

const progressWidth = computed(() =>
  rawPercent.value > 0 ? Math.max(rawPercent.value, 2) : 0
)

const progressLabel = computed(() => {
  if (rawPercent.value <= 0) return '暂无认购'
  if (rawPercent.value < 0.01) return '<0.01%'
  if (rawPercent.value < 1) return `${rawPercent.value.toFixed(2)}%`
  if (rawPercent.value < 10) return `${rawPercent.value.toFixed(1)}%`
  if (rawPercent.value >= 100) return '100%'
  return `${Math.round(rawPercent.value)}%`
})
</script>

<style scoped>
.task-card {
  display: block;
  transition: transform 0.15s ease;
}

.task-card + .task-card {
  margin-top: 12px;
}

.task-card:active {
  transform: scale(0.99);
}

.task-card-top {
  display: flex;
  gap: 12px;
}

.task-cover {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  background: linear-gradient(145deg, var(--primary-soft), #fff);
  font-size: 26px;
}

.task-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 5px;
}

.sold-out {
  padding: 2px 7px;
  border-radius: 999px;
  background: #f1f3f7;
  color: var(--muted);
  font-size: 11px;
}

.task-card h3 {
  margin: 0;
  font-size: 16px;
}

.task-subtitle {
  display: -webkit-box;
  margin: 5px 0 0;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 1;
}

.task-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}

.task-stats div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.task-stats span {
  color: var(--muted);
  font-size: 11px;
}

.task-stats strong {
  font-size: 12px;
  white-space: nowrap;
}

.task-progress {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
}

.progress-track {
  flex: 1;
  height: 6px;
  overflow: hidden;
  border-radius: 999px;
  background: #f0f2f7;
}

.progress-track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--primary), var(--primary-2));
}

.progress-text {
  flex: 0 0 auto;
  font-size: 11px;
  white-space: nowrap;
}
</style>
