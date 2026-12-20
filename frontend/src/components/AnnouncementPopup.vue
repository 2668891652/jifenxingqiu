<template>
  <Teleport to="body">
    <div v-if="visible" class="announcement-mask" @click.self="close">
      <section
        class="announcement-modal"
        role="dialog"
        aria-modal="true"
        aria-label="公告"
      >
        <header class="announcement-head">
          <div>
            <span class="tag">公告</span>
            <h2>最新公告</h2>
          </div>
          <button class="announcement-close" type="button" aria-label="关闭" @click="close">
            ×
          </button>
        </header>

        <div class="announcement-body">
          <article v-for="item in list" :key="item.id" class="announcement-item">
            <div class="announcement-meta">
              <span v-if="item.is_top" class="tag top-tag">置顶</span>
              <span class="muted">{{ formatDate(item.published_at, true) }}</span>
            </div>
            <h3>{{ item.title }}</h3>
            <p class="announcement-content">{{ item.content }}</p>
          </article>
        </div>

        <footer class="announcement-actions">
          <RouterLink class="link" to="/announcements" @click="close">
            查看全部公告 ›
          </RouterLink>
          <button class="btn" type="button" @click="close">我知道了</button>
        </footer>
      </section>
    </div>
  </Teleport>
</template>

<script setup>
import { onUnmounted, ref, watch } from 'vue'
import { getPopupAnnouncements } from '../api'
import { useUserStore } from '../stores/user'
import { formatDate } from '../utils/format'

const userStore = useUserStore()
const visible = ref(false)
const list = ref([])
let loaded = false
let previousOverflow = ''

async function loadAnnouncements() {
  if (loaded) return
  loaded = true
  try {
    const data = await getPopupAnnouncements()
    list.value = data.list || []
    if (list.value.length) visible.value = true
  } catch {
    // 加载失败时不打扰用户
  }
}

function close() {
  visible.value = false
}

watch(
  () => userStore.isLogin,
  (loggedIn) => {
    if (loggedIn) {
      loadAnnouncements()
    } else {
      loaded = false
      list.value = []
      visible.value = false
    }
  },
  { immediate: true }
)

watch(visible, (open) => {
  if (open) {
    previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
  } else {
    document.body.style.overflow = previousOverflow
  }
})

onUnmounted(() => {
  if (visible.value) document.body.style.overflow = previousOverflow
})
</script>

<style scoped>
.announcement-mask {
  position: fixed;
  inset: 0;
  z-index: 300;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  background: rgba(13, 17, 23, 0.58);
  backdrop-filter: blur(4px);
}

.announcement-modal {
  display: flex;
  flex-direction: column;
  width: min(440px, 100%);
  max-height: min(84vh, 720px);
  padding: 18px;
  border-radius: 22px;
  background: var(--card);
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.28);
}

.announcement-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.announcement-head h2 {
  margin: 8px 0 0;
  font-size: 18px;
}

.announcement-close {
  flex: 0 0 auto;
  width: 34px;
  height: 34px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: var(--bg);
  color: var(--muted);
  font-size: 22px;
  line-height: 1;
  cursor: pointer;
}

.announcement-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0 -4px;
  padding: 0 4px;
  overflow-y: auto;
}

.announcement-item {
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--bg);
}

.announcement-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.top-tag {
  background: var(--primary);
  color: #fff;
}

.announcement-item h3 {
  margin: 8px 0 6px;
  font-size: 15px;
  line-height: 1.5;
}

.announcement-content {
  margin: 0;
  color: var(--text);
  font-size: 13px;
  line-height: 1.75;
  white-space: pre-wrap;
  word-break: break-word;
}

.announcement-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 14px;
}

.announcement-actions .link {
  font-size: 12px;
  white-space: nowrap;
}

.announcement-actions .btn {
  flex: 1;
  min-height: 42px;
}
</style>
