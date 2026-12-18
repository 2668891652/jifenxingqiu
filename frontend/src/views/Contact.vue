<template>
  <div class="page no-tab">
    <NavBar title="联系我们" />

    <section class="contact-hero">
      <div class="contact-hero-icon">💬</div>
      <h2>联系我们</h2>
      <p>扫描或识别下方图片联系管理员；图片由管理员在后台设置。</p>
    </section>

    <div v-if="loading" class="loading">加载中...</div>
    <template v-else-if="image">
      <div class="card contact-image-card">
        <img :src="image" alt="联系我们图片" class="contact-image" />
      </div>
    </template>
    <EmptyState v-else icon="🖼️" text="管理员暂未设置联系图片" />

    <RouterLink class="btn btn-ghost back-button" to="/me">返回我的</RouterLink>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getContactImage } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'

const image = ref('')
const loading = ref(true)

onMounted(async () => {
  try {
    const data = await getContactImage()
    image.value = data.image || ''
  } catch {
    image.value = ''
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.contact-hero {
  padding: 6px 0 18px;
  text-align: center;
}

.contact-hero-icon {
  display: grid;
  place-items: center;
  width: 72px;
  height: 72px;
  margin: 0 auto 12px;
  border-radius: 24px;
  background: linear-gradient(145deg, var(--primary), var(--primary-2));
  box-shadow: 0 14px 30px color-mix(in srgb, var(--primary) 28%, transparent);
  font-size: 34px;
}

.contact-hero h2 {
  margin: 0 0 6px;
  font-size: 20px;
}

.contact-hero p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.7;
}

.contact-image-card {
  margin-bottom: 14px;
  padding: 12px;
}

.contact-image {
  display: block;
  width: 100%;
  height: auto;
  border-radius: 14px;
}

.back-button {
  margin-top: 4px;
}
</style>
