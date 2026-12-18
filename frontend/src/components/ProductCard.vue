<template>
  <RouterLink class="product-card card" :to="`/mall/${product.id}`">
    <div class="product-cover">
      <img
        v-if="isImageCover(product.cover)"
        :src="product.cover"
        :alt="product.title"
      />
      <span v-else>{{ product.cover || '🛍️' }}</span>
    </div>
    <h3>{{ product.title }}</h3>
    <div class="product-meta">
      <span class="price">{{ formatPoints(product.points_price) }} 积分</span>
      <span class="muted">{{ product.stock > 0 ? `库存 ${product.stock}` : '已售罄' }}</span>
    </div>
  </RouterLink>
</template>

<script setup>
import { formatPoints, isImageCover } from '../utils/format'

defineProps({
  product: { type: Object, required: true }
})
</script>

<style scoped>
.product-card {
  display: block;
  padding: 12px;
  transition: transform 0.15s ease;
}

.product-card:active {
  transform: scale(0.98);
}

.product-cover {
  display: grid;
  place-items: center;
  height: 112px;
  margin-bottom: 10px;
  overflow: hidden;
  border-radius: 14px;
  background: linear-gradient(145deg, #f8f9fc, var(--primary-soft));
  font-size: 46px;
}

.product-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-card h3 {
  margin: 0 0 7px;
  overflow: hidden;
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.price {
  color: var(--primary);
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
}

.product-meta .muted {
  font-size: 11px;
  white-space: nowrap;
}
</style>
