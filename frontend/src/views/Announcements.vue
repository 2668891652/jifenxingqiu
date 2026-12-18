<template>
  <div class="page no-tab">
    <NavBar title="公告资讯" />

    <div v-if="loading && !list.length" class="loading">加载中...</div>
    <template v-else>
      <RouterLink
        v-for="item in list"
        :key="item.id"
        class="announcement-card card"
        :to="`/announcements/${item.id}`"
      >
        <div class="row-between">
          <div class="row">
            <span v-if="item.is_top" class="tag">置顶</span>
            <span class="muted">{{ formatDate(item.published_at) }}</span>
          </div>
          <span class="arrow">›</span>
        </div>
        <h3>{{ item.title }}</h3>
      </RouterLink>

      <EmptyState v-if="!list.length" icon="📣" text="暂无公告" />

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
import { getAnnouncements } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { formatDate } from '../utils/format'

const list = ref([])
const page = ref(1)
const pages = ref(0)
const loading = ref(false)

async function load(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    list.value = []
  }
  try {
    const data = await getAnnouncements({ page: page.value, size: 10 })
    list.value = reset ? data.list : [...list.value, ...data.list]
    pages.value = data.pages
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

function loadMore() {
  if (loading.value || page.value >= pages.value) return
  page.value += 1
  load()
}

onMounted(() => load(true))
</script>

<style scoped>
.announcement-card {
  display: block;
  margin-bottom: 12px;
}

.announcement-card h3 {
  margin: 10px 0 0;
  font-size: 15px;
  line-height: 1.55;
}

.arrow {
  color: var(--muted);
  font-size: 22px;
}

.more-button {
  margin-top: 16px;
}
</style>
