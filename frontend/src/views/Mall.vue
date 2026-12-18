<template>
  <div class="page">
    <header class="page-header">
      <div>
        <h1>积分商城</h1>
        <p class="muted">用积分兑换喜欢的商品</p>
      </div>
      <div class="mall-points">
        <span>我的积分</span>
        <strong>{{ formatPoints(walletPoints) }}</strong>
      </div>
    </header>

    <div class="section-head">
      <h2>全部商品</h2>
      <span class="muted">共 {{ total }} 件</span>
    </div>

    <div v-if="loading && !products.length" class="loading">加载中...</div>
    <template v-else>
      <div class="product-grid">
        <ProductCard v-for="product in products" :key="product.id" :product="product" />
      </div>
      <EmptyState v-if="!products.length" text="暂无商品" />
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
import { getProducts, getWallet } from '../api'
import EmptyState from '../components/EmptyState.vue'
import ProductCard from '../components/ProductCard.vue'
import { formatPoints } from '../utils/format'

const products = ref([])
const page = ref(1)
const pages = ref(0)
const total = ref(0)
const loading = ref(false)
const walletPoints = ref(0)

async function load(reset = false) {
  if (loading.value) return
  loading.value = true
  if (reset) {
    page.value = 1
    products.value = []
  }
  try {
    const data = await getProducts({ page: page.value, size: 20 })
    products.value = reset ? data.list : [...products.value, ...data.list]
    pages.value = data.pages
    total.value = data.total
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

onMounted(async () => {
  try {
    const wallet = await getWallet()
    walletPoints.value = wallet.points
  } catch {
    // 忽略，商品仍可浏览
  }
  await load(true)
})
</script>

<style scoped>
.mall-points {
  display: flex;
  flex: 0 0 auto;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}

.mall-points span {
  color: var(--muted);
  font-size: 11px;
}

.mall-points strong {
  color: var(--primary);
  font-size: 20px;
}

.more-button {
  margin-top: 16px;
}
</style>
