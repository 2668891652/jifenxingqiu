<template>
  <div>
    <div class="section-head">
      <h2>积分计划</h2>
      <button class="btn btn-small add-button" type="button" @click="openCreate">
        ＋ 新增计划
      </button>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>

    <template v-else>
      <div v-for="task in list" :key="task.id" class="card task-row">
        <div class="task-top">
          <div class="task-cover">{{ task.cover }}</div>
          <div class="grow">
            <div class="task-title-row">
              <h3>{{ task.title }}</h3>
              <span class="tag">
                {{ task.plan_type === 'trial' ? '体验计划' : '其他计划' }}
              </span>
              <span class="tag" :class="{ off: task.status === 0 }">
                {{ task.status === 1 ? '上架' : '下架' }}
              </span>
            </div>
            <p class="muted task-desc">{{ task.subtitle || task.description || '—' }}</p>
          </div>
        </div>

        <div class="task-meta">
          <span>周期 {{ task.cycle_days }} 天</span>
          <span>单份 {{ task.unit_points }} 积分</span>
          <span>总收益率 {{ formatRate(task.total_rate) }}</span>
          <span>每份赠碎片 {{ task.fragment_reward || 0 }}</span>
          <span>已售 {{ task.sold_units }}/{{ task.total_units }}</span>
          <span>最少 {{ task.min_units }} · 限购 {{ task.per_user_limit }}</span>
        </div>

        <div class="task-actions">
          <button class="btn btn-ghost btn-small" type="button" @click="openEdit(task)">
            编辑
          </button>
          <button
            class="btn btn-plain btn-small"
            type="button"
            :disabled="workingId === task.id"
            @click="toggleStatus(task)"
          >
            {{ workingId === task.id ? '处理中...' : task.status === 1 ? '下架' : '上架' }}
          </button>
        </div>
      </div>

      <EmptyState v-if="!list.length" icon="📈" text="还没有积分计划" />
    </template>

    <AdminModal
      v-if="modalOpen"
      :title="editingId ? '编辑计划' : '新增计划'"
      @close="modalOpen = false"
    >
      <form @submit.prevent="submit">
        <div class="field">
          <label for="task-title">标题</label>
          <input id="task-title" v-model.trim="form.title" class="input" maxlength="100" />
        </div>
        <div class="field">
          <label for="task-subtitle">副标题</label>
          <input id="task-subtitle" v-model.trim="form.subtitle" class="input" maxlength="200" />
        </div>
        <div class="field-grid">
          <div class="field">
            <label for="task-cover">图标</label>
            <input id="task-cover" v-model.trim="form.cover" class="input" maxlength="16" />
          </div>
          <div class="field">
            <label for="task-tag">标签</label>
            <input id="task-tag" v-model.trim="form.tag" class="input" maxlength="30" />
          </div>
          <div class="field">
            <label for="task-cycle">周期（天）</label>
            <input id="task-cycle" v-model.number="form.cycle_days" class="input" type="number" min="1" max="365" />
          </div>
          <div class="field">
            <label for="task-unit-points">单份积分</label>
            <input id="task-unit-points" v-model.number="form.unit_points" class="input" type="number" min="1" />
          </div>
          <div class="field">
            <label for="task-total-rate">总收益率</label>
            <input
              id="task-total-rate"
              v-model.number="form.total_rate"
              class="input"
              type="number"
              step="0.0001"
              min="0"
            />
          </div>
          <div class="field">
            <label for="task-total">总份数</label>
            <input id="task-total" v-model.number="form.total_units" class="input" type="number" min="1" />
          </div>
          <div class="field">
            <label for="task-min">最少认购</label>
            <input id="task-min" v-model.number="form.min_units" class="input" type="number" min="1" />
          </div>
          <div class="field">
            <label for="task-limit">每人限购</label>
            <input id="task-limit" v-model.number="form.per_user_limit" class="input" type="number" min="1" />
          </div>
        </div>
        <div class="field">
          <label for="task-plan-type">计划类型</label>
          <select id="task-plan-type" v-model="form.plan_type" class="input">
            <option value="standard">其他计划</option>
            <option value="trial">体验计划</option>
          </select>
          <span class="field-help">
            仅认购体验计划为体验用户；认购其他计划为 VIP 用户；等级由系统自动更新。
          </span>
        </div>
        <div class="field">
          <label for="task-fragment-reward">每份赠送星球碎片</label>
          <input
            id="task-fragment-reward"
            v-model.number="form.fragment_reward"
            class="input"
            type="number"
            min="0"
            step="1"
          />
          <span class="field-help">用户每认购 1 份，赠送对应数量的星球碎片；填 0 表示不赠送。</span>
        </div>
        <div class="field">
          <label for="task-status">状态</label>
          <select id="task-status" v-model.number="form.status" class="input">
            <option :value="1">上架</option>
            <option :value="0">下架</option>
          </select>
        </div>
        <div class="field">
          <label for="task-description">说明</label>
          <textarea
            id="task-description"
            v-model.trim="form.description"
            class="input textarea"
            rows="3"
            maxlength="2000"
          />
        </div>
        <p class="muted form-hint">总收益率填小数，例如 0.084 表示整个周期 8.4%。</p>
        <div class="form-actions">
          <button class="btn btn-ghost" type="button" @click="modalOpen = false">取消</button>
          <button class="btn" type="submit" :disabled="saving">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </form>
    </AdminModal>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { createAdminTask, getAdminTasks, updateAdminTask } from '../../api'
import AdminModal from '../../components/AdminModal.vue'
import EmptyState from '../../components/EmptyState.vue'
import { formatRate } from '../../utils/format'
import { showToast } from '../../utils/toast'

const defaultForm = () => ({
  title: '',
  subtitle: '',
  cover: '✨',
  tag: '稳健',
  plan_type: 'standard',
  fragment_reward: 0,
  cycle_days: 7,
  unit_points: 100,
  total_rate: 0.05,
  total_units: 10,
  min_units: 1,
  per_user_limit: 1,
  status: 1,
  description: ''
})

const list = ref([])
const loading = ref(true)
const modalOpen = ref(false)
const editingId = ref(null)
const saving = ref(false)
const workingId = ref(null)
const form = reactive(defaultForm())

async function load() {
  loading.value = true
  try {
    const data = await getAdminTasks({ page: 1, size: 50 })
    list.value = data.list
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  Object.assign(form, defaultForm())
  modalOpen.value = true
}

function openEdit(task) {
  editingId.value = task.id
  Object.assign(form, {
    title: task.title,
    subtitle: task.subtitle,
    cover: task.cover,
    tag: task.tag,
    plan_type: task.plan_type || 'standard',
    fragment_reward: task.fragment_reward || 0,
    cycle_days: task.cycle_days,
    unit_points: task.unit_points,
    total_rate: task.total_rate,
    total_units: task.total_units,
    min_units: task.min_units,
    per_user_limit: task.per_user_limit,
    status: task.status,
    description: task.description
  })
  modalOpen.value = true
}

function payload() {
  return {
    title: form.title,
    subtitle: form.subtitle,
    cover: form.cover,
    tag: form.tag,
    plan_type: form.plan_type,
    fragment_reward: form.fragment_reward || 0,
    cycle_days: form.cycle_days,
    unit_points: form.unit_points,
    total_rate: form.total_rate,
    total_units: form.total_units,
    min_units: form.min_units,
    per_user_limit: form.per_user_limit,
    status: form.status,
    description: form.description
  }
}

function taskPayload(task) {
  return {
    title: task.title,
    subtitle: task.subtitle,
    cover: task.cover,
    tag: task.tag,
    plan_type: task.plan_type || 'standard',
    fragment_reward: task.fragment_reward || 0,
    cycle_days: task.cycle_days,
    unit_points: task.unit_points,
    total_rate: task.total_rate,
    total_units: task.total_units,
    min_units: task.min_units,
    per_user_limit: task.per_user_limit,
    status: task.status,
    description: task.description
  }
}

async function submit() {
  if (!form.title) {
    showToast('请输入计划标题', 'error')
    return
  }
  saving.value = true
  try {
    if (editingId.value) await updateAdminTask(editingId.value, payload())
    else await createAdminTask(payload())
    showToast(editingId.value ? '计划已更新' : '计划已创建', 'success')
    modalOpen.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function toggleStatus(task) {
  if (workingId.value) return
  workingId.value = task.id
  try {
    await updateAdminTask(task.id, {
      ...taskPayload(task),
      status: task.status === 1 ? 0 : 1
    })
    showToast(task.status === 1 ? '计划已下架' : '计划已上架', 'success')
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    workingId.value = null
  }
}

onMounted(load)
</script>

<style scoped>
.add-button {
  width: auto;
  min-height: 36px;
  padding: 6px 12px;
  font-size: 12px;
  white-space: nowrap;
}

.task-row {
  margin-bottom: 12px;
  padding: 14px;
}

.task-top {
  display: flex;
  gap: 10px;
}

.task-cover {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 14px;
  background: var(--primary-soft);
  font-size: 22px;
}

.task-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.task-title-row h3 {
  margin: 0;
  font-size: 15px;
}

.tag.off {
  background: #f1f3f7;
  color: var(--muted);
}

.task-desc {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.5;
}

.task-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin: 12px 0;
  color: var(--muted);
  font-size: 11px;
}

.task-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.form-hint {
  margin: -4px 0 0;
}
</style>
