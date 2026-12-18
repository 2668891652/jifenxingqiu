<template>
  <div class="page">
    <header class="page-header">
      <div>
        <h1>积分计划</h1>
        <p class="muted">选择计划，按周期获取收益</p>
      </div>
      <span class="tag">共 {{ total }} 个</span>
    </header>
    <p class="muted level-rule">
      等级规则：新用户为普通用户；仅认购体验计划为体验用户；认购其他计划为 VIP 用户；SVIP 仅可由管理员设置。
    </p>

    <div class="chip-row">
      <button
        v-for="tag in tags"
        :key="tag"
        class="chip"
        :class="{ active: activeTag === tag }"
        type="button"
        @click="selectTag(tag)"
      >
        {{ tag }}
      </button>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>
    <template v-else>
      <TaskCard v-for="task in list" :key="task.id" :task="task" />
      <EmptyState v-if="!list.length" text="这个分类下暂无计划" />
      <button
        v-if="page < pages"
        class="btn btn-ghost more-button"
        type="button"
        :disabled="loading"
        @click="loadMore"
      >
        {{ loading ? '加载中...' : '加载更多' }}
      </button>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getTasks, getTaskTags } from '../api'
import EmptyState from '../components/EmptyState.vue'
import TaskCard from '../components/TaskCard.vue'

const tags = ref(['全部'])
const activeTag = ref('全部')
const list = ref([])
const page = ref(1)
const pages = ref(0)
const total = ref(0)
const loading = ref(false)

async function load(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    list.value = []
  }
  try {
    const params = { page: page.value, size: 10 }
    if (activeTag.value !== '全部') params.tag = activeTag.value
    const data = await getTasks(params)
    list.value = reset ? data.list : [...list.value, ...data.list]
    pages.value = data.pages
    total.value = data.total
  } catch {
    // 拦截器已经提示
  } finally {
    loading.value = false
  }
}

function selectTag(tag) {
  if (activeTag.value === tag) return
  activeTag.value = tag
  load(true)
}

function loadMore() {
  if (loading.value || page.value >= pages.value) return
  page.value += 1
  load()
}

onMounted(async () => {
  try {
    const data = await getTaskTags()
    tags.value = ['全部', ...data]
  } catch {
    // 标签加载失败也不影响列表
  }
  await load(true)
})
</script>

<style scoped>
.level-rule {
  margin: -2px 0 10px;
  font-size: 12px;
  line-height: 1.6;
}

.more-button {
  margin-top: 16px;
}
</style>
