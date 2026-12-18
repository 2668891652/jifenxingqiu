<template>
  <div>
    <div class="section-head">
      <h2>联系我们图片</h2>
      <span class="muted">联系我们页面只展示这一张图片</span>
    </div>

    <div class="card contact-admin-card">
      <p class="muted tip">
        支持 JPG / PNG / WebP，上传后会自动压缩到最大 1200px；保存后联系我们页面只展示这张图片，不再展示邮箱、微信等其他联系方式。
      </p>

      <div class="preview">
        <img v-if="imageData" :src="imageData" alt="联系我们图片预览" />
        <div v-else class="preview-empty">
          <span>🖼️</span>
          <p class="muted">暂未设置联系图片</p>
        </div>
      </div>

      <div class="actions">
        <button class="btn btn-ghost btn-small" type="button" @click="pickImage">
          选择图片
        </button>
        <button
          v-if="imageData"
          class="btn btn-plain btn-small"
          type="button"
          :disabled="saving"
          @click="clearImage"
        >
          清除
        </button>
        <button
          class="btn btn-small"
          type="button"
          :disabled="saving || !dirty"
          @click="saveImage"
        >
          {{ saving ? '保存中...' : '保存图片' }}
        </button>
      </div>

      <input
        ref="fileInput"
        class="file-input"
        type="file"
        accept="image/png,image/jpeg,image/webp"
        @change="onFileChange"
      />
      <p v-if="updatedAt" class="muted updated">
        最近更新：{{ formatDate(updatedAt, true) }}
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getAdminContact, updateAdminContact } from '../../api'
import { formatDate } from '../../utils/format'
import { showToast } from '../../utils/toast'

const imageData = ref('')
const updatedAt = ref('')
const dirty = ref(false)
const saving = ref(false)
const fileInput = ref(null)

async function load() {
  try {
    const data = await getAdminContact()
    imageData.value = data.image || ''
    updatedAt.value = data.updated_at || ''
    dirty.value = false
  } catch {
    // 拦截器已提示
  }
}

function pickImage() {
  fileInput.value?.click()
}

function clearImage() {
  imageData.value = ''
  dirty.value = true
}

function onFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    showToast('仅支持 JPG / PNG / WebP 图片', 'error')
    return
  }
  if (file.size > 5 * 1024 * 1024) {
    showToast('图片不能超过 5MB', 'error')
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    const img = new Image()
    img.onload = () => {
      const canvas = document.createElement('canvas')
      const maxSide = 1200
      const scale = Math.min(1, maxSide / Math.max(img.width, img.height))
      canvas.width = Math.max(1, Math.round(img.width * scale))
      canvas.height = Math.max(1, Math.round(img.height * scale))
      const ctx = canvas.getContext('2d')
      if (!ctx) {
        showToast('图片处理失败', 'error')
        return
      }
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      imageData.value = canvas.toDataURL('image/jpeg', 0.85)
      dirty.value = true
    }
    img.onerror = () => showToast('图片读取失败', 'error')
    img.src = reader.result
  }
  reader.onerror = () => showToast('图片读取失败', 'error')
  reader.readAsDataURL(file)
}

async function saveImage() {
  if (saving.value || !dirty.value) return
  saving.value = true
  try {
    const data = await updateAdminContact({ image: imageData.value })
    imageData.value = data.image || ''
    updatedAt.value = data.updated_at || ''
    dirty.value = false
    showToast(imageData.value ? '联系图片已保存' : '联系图片已清除', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.contact-admin-card {
  padding: 14px;
}

.tip {
  margin: 0 0 12px;
  line-height: 1.6;
}

.preview {
  display: grid;
  place-items: center;
  min-height: 180px;
  margin-bottom: 12px;
  overflow: hidden;
  border: 1px dashed var(--border);
  border-radius: 14px;
  background: var(--bg);
}

.preview img {
  display: block;
  width: 100%;
  height: auto;
  max-height: 420px;
  object-fit: contain;
}

.preview-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 28px 0;
}

.preview-empty span {
  font-size: 32px;
}

.preview-empty p {
  margin: 0;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.btn-small {
  width: auto;
  min-height: 38px;
  padding: 8px 14px;
  font-size: 12px;
}

.file-input {
  display: none;
}

.updated {
  margin: 10px 0 0;
  font-size: 11px;
}
</style>
