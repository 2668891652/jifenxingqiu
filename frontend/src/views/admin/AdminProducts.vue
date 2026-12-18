<template>
  <div>
    <div class="section-head">
      <h2>商城商品</h2>
      <button class="btn btn-small add-button" type="button" @click="openCreate">
        ＋ 新增商品
      </button>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>

    <template v-else>
      <div v-for="product in list" :key="product.id" class="card product-row">
        <div class="product-top">
          <div class="product-cover">
            <img
              v-if="isImageCover(product.cover)"
              :src="product.cover"
              :alt="product.title"
            />
            <span v-else>{{ product.cover || '🛍️' }}</span>
          </div>
          <div class="grow">
            <div class="product-title-row">
              <h3>{{ product.title }}</h3>
              <span class="tag" :class="{ off: product.status === 0 }">
                {{ product.status === 1 ? '上架' : '下架' }}
              </span>
            </div>
            <p class="muted product-desc">{{ product.description || '—' }}</p>
          </div>
        </div>

        <div class="product-meta">
          <span>价格 {{ formatPoints(product.points_price) }} 积分</span>
          <span>库存 {{ product.stock }}</span>
          <span>已兑换 {{ product.exchanged }}</span>
        </div>

        <div class="product-actions">
          <button class="btn btn-ghost btn-small" type="button" @click="openEdit(product)">
            编辑
          </button>
          <button
            class="btn btn-plain btn-small"
            type="button"
            :disabled="workingId === product.id"
            @click="toggleStatus(product)"
          >
            {{ workingId === product.id ? '处理中...' : product.status === 1 ? '下架' : '上架' }}
          </button>
        </div>
      </div>

      <EmptyState v-if="!list.length" icon="🛍️" text="还没有商品" />
    </template>

    <AdminModal
      v-if="modalOpen"
      :title="editingId ? '编辑商品' : '新增商品'"
      @close="modalOpen = false"
    >
      <form @submit.prevent="submit">
        <div class="field">
          <label for="product-title">标题</label>
          <input id="product-title" v-model.trim="form.title" class="input" maxlength="100" />
        </div>
        <div class="field">
          <label>商品图片</label>
          <div class="cover-picker">
            <div class="cover-preview">
              <img
                v-if="isImageCover(form.cover)"
                :src="form.cover"
                alt="商品图片预览"
              />
              <span v-else>{{ form.cover || '🛍️' }}</span>
            </div>
            <div class="cover-picker-info">
              <button
                class="btn btn-ghost btn-small cover-button"
                type="button"
                @click="pickCover"
              >
                选择图片
              </button>
              <span class="field-help">
                支持 JPG / PNG / WebP，自动压缩到最大 1200px；建议使用 4:3 或 1:1 图片。
              </span>
              <span
                v-if="form.cover && !isImageCover(form.cover)"
                class="field-help cover-warning"
              >
                当前是旧版 emoji 图标，请上传图片后再保存。
              </span>
            </div>
          </div>
          <input
            ref="coverInput"
            class="file-input"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            @change="onCoverChange"
          />
        </div>
        <div class="field-grid">
          <div class="field">
            <label for="product-status">状态</label>
            <select id="product-status" v-model.number="form.status" class="input">
              <option :value="1">上架</option>
              <option :value="0">下架</option>
            </select>
          </div>
          <div class="field">
            <label for="product-price">所需积分</label>
            <input id="product-price" v-model.number="form.points_price" class="input" type="number" min="1" />
          </div>
          <div class="field">
            <label for="product-stock">库存</label>
            <input id="product-stock" v-model.number="form.stock" class="input" type="number" min="0" />
          </div>
        </div>
        <div class="field">
          <label for="product-description">说明</label>
          <textarea
            id="product-description"
            v-model.trim="form.description"
            class="input textarea"
            rows="3"
            maxlength="2000"
          />
        </div>
        <div class="form-actions">
          <button class="btn btn-ghost" type="button" @click="modalOpen = false">取消</button>
          <button class="btn" type="submit" :disabled="saving">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </form>
    </AdminModal>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import {
  createAdminProduct,
  getAdminProducts,
  updateAdminProduct
} from '../../api'
import AdminModal from '../../components/AdminModal.vue'
import EmptyState from '../../components/EmptyState.vue'
import { formatPoints, isImageCover } from '../../utils/format'
import { showToast } from '../../utils/toast'

const defaultForm = () => ({
  title: '',
  cover: '',
  points_price: 100,
  stock: 10,
  status: 1,
  description: ''
})

const list = ref([])
const loading = ref(true)
const modalOpen = ref(false)
const editingId = ref(null)
const saving = ref(false)
const workingId = ref(null)
const coverInput = ref(null)
const form = reactive(defaultForm())

async function load() {
  loading.value = true
  try {
    const data = await getAdminProducts({ page: 1, size: 50 })
    list.value = data.list
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  Object.assign(form, defaultForm())
  modalOpen.value = true
}

function openEdit(product) {
  editingId.value = product.id
  Object.assign(form, {
    title: product.title,
    cover: product.cover,
    points_price: product.points_price,
    stock: product.stock,
    status: product.status,
    description: product.description
  })
  modalOpen.value = true
}

function pickCover() {
  coverInput.value?.click()
}

function onCoverChange(event) {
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
      form.cover = canvas.toDataURL('image/jpeg', 0.85)
    }
    img.onerror = () => showToast('图片读取失败', 'error')
    img.src = reader.result
  }
  reader.onerror = () => showToast('图片读取失败', 'error')
  reader.readAsDataURL(file)
}

function payload() {
  return {
    title: form.title,
    cover: form.cover,
    points_price: form.points_price,
    stock: form.stock,
    status: form.status,
    description: form.description
  }
}

async function submit() {
  if (!form.title) {
    showToast('请输入商品标题', 'error')
    return
  }
  if (!isImageCover(form.cover)) {
    showToast('请上传商品图片', 'error')
    return
  }
  saving.value = true
  try {
    if (editingId.value) await updateAdminProduct(editingId.value, payload())
    else await createAdminProduct(payload())
    showToast(editingId.value ? '商品已更新' : '商品已创建', 'success')
    modalOpen.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function toggleStatus(product) {
  if (workingId.value) return
  workingId.value = product.id
  try {
    await updateAdminProduct(product.id, {
      title: product.title,
      cover: product.cover,
      points_price: product.points_price,
      stock: product.stock,
      status: product.status === 1 ? 0 : 1,
      description: product.description
    })
    showToast(product.status === 1 ? '商品已下架' : '商品已上架', 'success')
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    workingId.value = null
  }
}

onMounted(load)
</script>

<style scoped>
.add-button {
  width: auto;
  min-height: 36px;
  padding: 6px 12px;
  font-size: 12px;
  white-space: nowrap;
}

.product-row {
  margin-bottom: 12px;
  padding: 14px;
}

.product-top {
  display: flex;
  gap: 10px;
}

.product-cover {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 54px;
  height: 54px;
  overflow: hidden;
  border-radius: 14px;
  background: var(--primary-soft);
  font-size: 22px;
}

.product-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-picker {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px;
  border: 1px dashed var(--border);
  border-radius: 14px;
  background: var(--bg);
}

.cover-preview {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 88px;
  height: 88px;
  overflow: hidden;
  border-radius: 14px;
  background: linear-gradient(145deg, #f8f9fc, var(--primary-soft));
  font-size: 34px;
}

.cover-preview img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-picker-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}

.cover-button {
  width: auto;
  min-height: 34px;
  padding: 6px 12px;
  font-size: 12px;
}

.file-input {
  display: none;
}

.cover-warning {
  color: #a15c00;
}

.product-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.product-title-row h3 {
  margin: 0;
  font-size: 15px;
}

.tag.off {
  background: #f1f3f7;
  color: var(--muted);
}

.product-desc {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.5;
}

.product-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin: 12px 0;
  color: var(--muted);
  font-size: 11px;
}

.product-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
