<template>
  <div class="page no-tab">
    <NavBar title="商品详情" />

    <div v-if="loading" class="loading">加载中...</div>

    <template v-else-if="product">
      <section class="product-hero">
        <div class="product-cover">
          <img
            v-if="isImageCover(product.cover)"
            :src="product.cover"
            :alt="product.title"
          />
          <span v-else>{{ product.cover || '🛍️' }}</span>
        </div>
        <h2>{{ product.title }}</h2>
        <p class="muted">{{ product.description }}</p>
      </section>

      <div class="card info-card">
        <div class="row-between">
          <span>所需积分</span>
          <strong class="price">{{ formatPoints(product.points_price) }} 积分</strong>
        </div>
        <div class="row-between">
          <span>库存</span>
          <strong>{{ product.stock }}</strong>
        </div>
        <div class="row-between">
          <span>我的积分</span>
          <strong>{{ formatPoints(walletPoints) }}</strong>
        </div>
      </div>

      <div class="card">
        <div class="row-between">
          <span>兑换数量</span>
          <div class="stepper">
            <button type="button" :disabled="qty <= 1" @click="step(-1)">−</button>
            <strong>{{ qty }}</strong>
            <button type="button" :disabled="qty >= maxQty" @click="step(1)">＋</button>
          </div>
        </div>
        <div class="row-between total-row">
          <span>合计</span>
          <strong>{{ formatPoints(totalCost) }} 积分</strong>
        </div>
      </div>

      <p v-if="!identityVerified" class="identity-tip">
        未完成身份认证，暂不能兑换商品。
        <RouterLink class="link" to="/settings">去认证 ›</RouterLink>
      </p>

      <div class="bottom-action">
        <button class="btn" type="button" :disabled="!canExchange || submitting" @click="exchange">
          {{
            product.stock <= 0
              ? '已售罄'
              : submitting
                ? '兑换中...'
                : `立即兑换 · ${formatPoints(totalCost)} 积分`
          }}
        </button>
      </div>
    </template>

    <EmptyState v-else text="商品不存在或已下架" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { exchangeProduct, getProduct, getWallet } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { useUserStore } from '../stores/user'
import { formatPoints, isImageCover } from '../utils/format'
import { ensureIdentity } from '../utils/identity'
import { showToast } from '../utils/toast'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const product = ref(null)
const walletPoints = ref(0)
const qty = ref(1)
const loading = ref(true)
const submitting = ref(false)
const identityVerified = computed(() => Boolean(userStore.user?.identity_verified))

const maxQty = computed(() => Math.max(0, product.value?.stock || 0))
const totalCost = computed(() => (product.value?.points_price || 0) * qty.value)
const canExchange = computed(
  () =>
    Boolean(product.value) &&
    product.value.stock >= qty.value &&
    walletPoints.value >= totalCost.value
)

async function load() {
  loading.value = true
  try {
    const [productData, walletData] = await Promise.all([
      getProduct(route.params.id),
      getWallet()
    ])
    product.value = productData
    walletPoints.value = walletData.points
  } catch {
    product.value = null
  } finally {
    loading.value = false
  }
}

function step(delta) {
  const next = qty.value + delta
  if (next < 1 || next > maxQty.value) return
  qty.value = next
}

async function exchange() {
  if (!ensureIdentity(userStore, router)) return
  if (!product.value || !canExchange.value || submitting.value) return
  submitting.value = true
  try {
    await exchangeProduct(product.value.id, { qty: qty.value })
    showToast('兑换成功', 'success')
    router.replace('/mall/orders')
  } catch {
    // 拦截器已提示（积分不足、库存不足等）
  } finally {
    submitting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.product-hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0 20px;
  text-align: center;
}

.product-cover {
  display: grid;
  place-items: center;
  width: min(260px, 78vw);
  height: 190px;
  margin-bottom: 14px;
  overflow: hidden;
  border-radius: 26px;
  background: linear-gradient(145deg, #f8f9fc, var(--primary-soft));
  box-shadow: var(--shadow);
  font-size: 66px;
}

.product-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-hero h2 {
  margin: 0 0 6px;
  font-size: 22px;
}

.product-hero p {
  margin: 0;
  line-height: 1.6;
}

.info-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-bottom: 12px;
  font-size: 13px;
}

.price {
  color: var(--primary);
  font-size: 17px;
}

.stepper {
  display: flex;
  align-items: center;
  gap: 14px;
}

.stepper button {
  width: 32px;
  height: 32px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: #fff;
  color: var(--text);
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
}

.stepper button:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.total-row {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.bottom-action {
  position: sticky;
  bottom: 0;
  margin: 18px -16px 0;
  padding: 12px 16px calc(8px + env(safe-area-inset-bottom));
  background: linear-gradient(to top, var(--bg) 72%, transparent);
}

</style>
