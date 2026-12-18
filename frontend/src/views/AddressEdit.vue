<template>
  <div class="page no-tab">
    <NavBar :title="isEdit ? '编辑地址' : '新增地址'" />

    <div v-if="loading" class="loading">加载中...</div>

    <form v-else class="form-card address-form" @submit.prevent="submit">
      <div class="field">
        <label for="address-name">收货人</label>
        <input
          id="address-name"
          v-model.trim="form.name"
          class="input"
          maxlength="20"
          placeholder="请输入收货人姓名"
        />
      </div>
      <div class="field">
        <label for="address-phone">手机号</label>
        <input
          id="address-phone"
          v-model.trim="form.phone"
          class="input"
          inputmode="numeric"
          maxlength="11"
          placeholder="请输入 11 位手机号"
        />
      </div>
      <div class="field">
        <label for="address-region">所在地区</label>
        <input
          id="address-region"
          v-model.trim="form.region"
          class="input"
          maxlength="50"
          placeholder="例如：广东省 深圳市 南山区"
        />
      </div>
      <div class="field">
        <label for="address-detail">详细地址</label>
        <textarea
          id="address-detail"
          v-model.trim="form.detail"
          class="input textarea"
          rows="3"
          maxlength="200"
          placeholder="街道、门牌号、楼栋等"
        />
      </div>

      <label class="checkbox-row">
        <input v-model="form.is_default" type="checkbox" />
        <span>设为默认地址</span>
      </label>
      <p class="muted form-hint">
        {{ isEdit ? '修改后点击保存即可。' : '第一个地址会自动设为默认地址。' }}
      </p>

      <button class="btn" type="submit" :disabled="submitting">
        {{ submitting ? '保存中...' : '保存地址' }}
      </button>
      <button class="btn btn-ghost cancel-button" type="button" :disabled="submitting" @click="router.back()">
        取消
      </button>
    </form>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createAddress, getAddress, updateAddress } from '../api'
import NavBar from '../components/NavBar.vue'
import { showToast } from '../utils/toast'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => Boolean(route.params.id))
const loading = ref(false)
const submitting = ref(false)
const form = reactive({
  name: '',
  phone: '',
  region: '',
  detail: '',
  is_default: false
})

async function load() {
  if (!isEdit.value) return
  loading.value = true
  try {
    const address = await getAddress(route.params.id)
    form.name = address.name
    form.phone = address.phone
    form.region = address.region
    form.detail = address.detail
    form.is_default = address.is_default
  } catch {
    router.replace('/addresses')
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!form.name) {
    showToast('请输入收货人姓名', 'error')
    return
  }
  if (!/^1\d{10}$/.test(form.phone)) {
    showToast('请输入 11 位手机号', 'error')
    return
  }
  if (!form.region) {
    showToast('请输入所在地区', 'error')
    return
  }
  if (!form.detail) {
    showToast('请输入详细地址', 'error')
    return
  }

  submitting.value = true
  const payload = {
    name: form.name.trim(),
    phone: form.phone,
    region: form.region.trim(),
    detail: form.detail.trim(),
    is_default: form.is_default
  }
  try {
    if (isEdit.value) await updateAddress(route.params.id, payload)
    else await createAddress(payload)
    showToast(isEdit.value ? '地址已更新' : '地址已添加', 'success')
    router.replace('/addresses')
  } catch {
    // 拦截器已提示
  } finally {
    submitting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.address-form .field {
  margin-bottom: 14px;
}

.textarea {
  min-height: 92px;
  line-height: 1.6;
  resize: vertical;
  font-family: inherit;
}

.checkbox-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 2px 0 6px;
  font-size: 14px;
  cursor: pointer;
}

.checkbox-row input {
  width: 18px;
  height: 18px;
  accent-color: var(--primary);
}

.form-hint {
  margin: 0 0 14px;
}

.cancel-button {
  margin-top: 10px;
}
</style>
