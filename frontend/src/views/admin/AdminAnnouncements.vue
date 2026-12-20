<template>
  <div>
    <div class="section-head">
      <h2>公告资讯</h2>
      <button class="btn btn-small add-button" type="button" @click="openCreate">
        ＋ 发布公告
      </button>
    </div>
    <p class="muted announcement-hint">
      发布后，用户进入应用时会自动弹窗看到最新 5 条公告（置顶优先）。
    </p>

    <div v-if="loading && !list.length" class="loading">加载中...</div>

    <template v-else>
      <div v-for="item in list" :key="item.id" class="card announcement-row">
        <div class="announcement-head">
          <div class="row">
            <span class="tag" :class="{ news: item.type === 'news' }">
              {{ item.type === 'news' ? '资讯' : '公告' }}
            </span>
            <span v-if="item.is_top" class="tag">置顶</span>
          </div>
          <span class="muted announcement-date">{{ formatDate(item.published_at, true) }}</span>
        </div>
        <h3>{{ item.title }}</h3>
        <p class="muted content-preview">{{ item.content }}</p>
        <div class="announcement-actions">
          <button class="btn btn-ghost btn-small" type="button" @click="openEdit(item)">
            编辑
          </button>
          <template v-if="pendingDeleteId === item.id">
            <button
              class="btn btn-small danger-button"
              type="button"
              :disabled="workingId === item.id"
              @click="confirmDelete(item.id)"
            >
              {{ workingId === item.id ? '删除中...' : '确认删除' }}
            </button>
            <button
              class="btn btn-plain btn-small"
              type="button"
              :disabled="workingId === item.id"
              @click="pendingDeleteId = null"
            >
              取消
            </button>
          </template>
          <button v-else class="btn btn-plain btn-small" type="button" @click="pendingDeleteId = item.id">
            删除
          </button>
        </div>
      </div>

      <EmptyState v-if="!list.length" icon="📣" text="还没有公告" />
    </template>

    <AdminModal
      v-if="modalOpen"
      :title="editingId ? '编辑公告' : '发布公告'"
      @close="modalOpen = false"
    >
      <form @submit.prevent="submit">
        <div class="field">
          <label for="announcement-title">标题</label>
          <input id="announcement-title" v-model.trim="form.title" class="input" maxlength="200" />
        </div>
        <div class="field-grid">
          <div class="field">
            <label for="announcement-type">类型</label>
            <select id="announcement-type" v-model="form.type" class="input">
              <option value="notice">公告</option>
              <option value="news">资讯</option>
            </select>
          </div>
          <div class="field">
            <label>置顶</label>
            <label class="checkbox-row">
              <input v-model="form.is_top" type="checkbox" />
              <span>置顶显示</span>
            </label>
          </div>
        </div>
        <div class="field">
          <label for="announcement-content">正文</label>
          <textarea
            id="announcement-content"
            v-model.trim="form.content"
            class="input textarea content-input"
            rows="8"
            maxlength="10000"
          />
        </div>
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
import {
  createAdminAnnouncement,
  deleteAdminAnnouncement,
  getAdminAnnouncements,
  updateAdminAnnouncement
} from '../../api'
import AdminModal from '../../components/AdminModal.vue'
import EmptyState from '../../components/EmptyState.vue'
import { formatDate } from '../../utils/format'
import { showToast } from '../../utils/toast'

const defaultForm = () => ({
  title: '',
  content: '',
  type: 'notice',
  is_top: false
})

const list = ref([])
const loading = ref(true)
const modalOpen = ref(false)
const editingId = ref(null)
const saving = ref(false)
const pendingDeleteId = ref(null)
const workingId = ref(null)
const form = reactive(defaultForm())

async function load() {
  loading.value = true
  try {
    const data = await getAdminAnnouncements({ page: 1, size: 50 })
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

function openEdit(item) {
  editingId.value = item.id
  Object.assign(form, {
    title: item.title,
    content: item.content,
    type: item.type,
    is_top: item.is_top
  })
  modalOpen.value = true
}

function payload() {
  return {
    title: form.title,
    content: form.content,
    type: form.type,
    is_top: form.is_top
  }
}

async function submit() {
  if (!form.title || !form.content) {
    showToast('标题和正文不能为空', 'error')
    return
  }
  saving.value = true
  try {
    if (editingId.value) await updateAdminAnnouncement(editingId.value, payload())
    else await createAdminAnnouncement(payload())
    showToast(editingId.value ? '公告已更新' : '公告已发布', 'success')
    modalOpen.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function confirmDelete(id) {
  if (workingId.value) return
  workingId.value = id
  try {
    await deleteAdminAnnouncement(id)
    showToast('公告已删除', 'success')
    pendingDeleteId.value = null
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

.announcement-hint {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.6;
}

.announcement-row {
  margin-bottom: 12px;
  padding: 14px;
}

.announcement-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.announcement-head .tag {
  padding: 2px 7px;
  font-size: 11px;
}

.tag.news {
  background: #eef4ff;
  color: #2b6de5;
}

.announcement-date {
  font-size: 11px;
}

.announcement-row h3 {
  margin: 10px 0 6px;
  font-size: 15px;
}

.content-preview {
  display: -webkit-box;
  margin: 0 0 12px;
  overflow: hidden;
  line-height: 1.6;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  white-space: pre-wrap;
}

.announcement-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.danger-button {
  border: 1px solid #ffd6d2;
  background: #fff1f0;
  color: #d93025;
}

.checkbox-row {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  font-size: 14px;
  cursor: pointer;
}

.checkbox-row input {
  width: 18px;
  height: 18px;
  accent-color: var(--primary);
}

.content-input {
  min-height: 160px;
}
</style>
