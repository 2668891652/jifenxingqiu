<template>
  <div class="page no-tab">
    <NavBar title="资讯详情" />

    <div v-if="loading" class="loading">加载中...</div>

    <article v-else-if="item" class="card article">
      <span v-if="item.is_top" class="tag">置顶</span>
      <h1>{{ item.title }}</h1>
      <p class="muted article-date">{{ formatDate(item.published_at, true) }}</p>
      <div class="article-content pre-wrap">{{ item.content }}</div>
    </article>

    <EmptyState v-else icon="📄" text="公告不存在" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getAnnouncement } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { formatDate } from '../utils/format'

const route = useRoute()
const item = ref(null)
const loading = ref(true)

async function load() {
  loading.value = true
  try {
    item.value = await getAnnouncement(route.params.id)
  } catch {
    item.value = null
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.article h1 {
  margin: 10px 0 0;
  font-size: 21px;
  line-height: 1.45;
}

.article-date {
  margin: 8px 0 18px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
}

.article-content {
  color: var(--text);
  font-size: 14px;
}
</style>
