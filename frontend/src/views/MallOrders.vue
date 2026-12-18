<template>
  <div class="page no-tab">
    <NavBar title="兑换记录" />

    <div v-if="loading && !list.length" class="loading">加载中...</div>
    <template v-else>
      <RouterLink
        v-for="order in list"
        :key="order.id"
        class="exchange-card card"
        to="/mall"
      >
        <div class="exchange-cover">
          <img
            v-if="isImageCover(order.product_cover)"
            :src="order.product_cover"
            :alt="order.product_title"
          />
          <span v-else>{{ order.product_cover || '🛍️' }}</span>
        </div>
        <div class="grow">
          <div class="row-between">
            <h3>{{ order.product_title }}</h3>
            <span class="tag">已完成</span>
          </div>
          <p class="muted exchange-meta">
            数量 × {{ order.qty }} · 消耗 {{ formatPoints(order.points_cost) }} 积分
          </p>
          <p class="muted exchange-meta">{{ formatDate(order.created_at, true) }} · {{ order.order_no }}</p>
        </div>
      </RouterLink>

      <EmptyState v-if="!list.length" icon="🎁" text="还没有兑换记录" />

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
import { getMallOrders } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { formatDate, formatPoints, isImageCover } from '../utils/format'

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
    const data = await getMallOrders({ page: page.value, size: 10 })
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
.exchange-card {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.exchange-cover {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 54px;
  height: 54px;
  overflow: hidden;
  border-radius: 16px;
  background: linear-gradient(145deg, #f8f9fc, var(--primary-soft));
  font-size: 28px;
}

.exchange-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.exchange-card h3 {
  margin: 0 0 4px;
  font-size: 15px;
}

.exchange-meta {
  margin: 3px 0 0;
  font-size: 11px;
  line-height: 1.5;
}

.more-button {
  margin-top: 16px;
}
</style>
