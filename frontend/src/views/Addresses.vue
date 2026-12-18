<template>
  <div class="page no-tab">
    <NavBar title="我的地址" />

    <div class="address-head">
      <p class="muted">管理收货地址，可以设置一个默认地址。</p>
      <RouterLink class="btn address-add" to="/addresses/new">＋ 新增地址</RouterLink>
    </div>

    <div v-if="loading && !list.length" class="loading">加载中...</div>

    <template v-else>
      <div
        v-for="address in list"
        :key="address.id"
        class="card address-card"
        :class="{ 'is-default': address.is_default }"
      >
        <div class="address-title">
          <span class="address-name">{{ address.name }}</span>
          <span class="address-phone">{{ address.phone }}</span>
          <span v-if="address.is_default" class="tag">默认</span>
        </div>
        <p class="address-text">{{ address.region }} {{ address.detail }}</p>

        <div class="address-actions">
          <button
            v-if="!address.is_default"
            class="btn btn-ghost btn-small"
            type="button"
            :disabled="workingId === address.id"
            @click="makeDefault(address)"
          >
            {{ workingId === address.id ? '设置中...' : '设为默认' }}
          </button>
          <RouterLink class="btn btn-ghost btn-small" :to="`/addresses/${address.id}/edit`">
            编辑
          </RouterLink>

          <template v-if="pendingDeleteId === address.id">
            <button
              class="btn btn-small danger-button"
              type="button"
              :disabled="workingId === address.id"
              @click="confirmDelete(address.id)"
            >
              {{ workingId === address.id ? '删除中...' : '确认删除' }}
            </button>
            <button
              class="btn btn-plain btn-small"
              type="button"
              :disabled="workingId === address.id"
              @click="pendingDeleteId = null"
            >
              取消
            </button>
          </template>
          <button
            v-else
            class="btn btn-plain btn-small"
            type="button"
            @click="pendingDeleteId = address.id"
          >
            删除
          </button>
        </div>
      </div>

      <EmptyState
        v-if="!list.length"
        icon="📍"
        text="还没有地址，点击右上角添加一个吧"
      />
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import {
  deleteAddress,
  getAddresses,
  setDefaultAddress
} from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { showToast } from '../utils/toast'

const list = ref([])
const loading = ref(true)
const pendingDeleteId = ref(null)
const workingId = ref(null)

async function load() {
  loading.value = true
  try {
    list.value = await getAddresses()
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

async function makeDefault(address) {
  if (workingId.value) return
  workingId.value = address.id
  try {
    await setDefaultAddress(address.id)
    showToast('已设为默认地址', 'success')
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    workingId.value = null
  }
}

async function confirmDelete(id) {
  if (workingId.value) return
  workingId.value = id
  try {
    await deleteAddress(id)
    showToast('地址已删除', 'success')
    pendingDeleteId.value = null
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
.address-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.address-head p {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
}

.address-add {
  flex: 0 0 auto;
  width: auto;
  min-height: 38px;
  padding: 8px 14px;
  font-size: 13px;
  white-space: nowrap;
}

.address-card {
  margin-bottom: 12px;
}

.address-card.is-default {
  border: 1px solid color-mix(in srgb, var(--primary) 35%, transparent);
}

.address-title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.address-name {
  font-size: 16px;
  font-weight: 700;
}

.address-phone {
  color: var(--muted);
  font-size: 13px;
}

.address-text {
  margin: 10px 0 14px;
  color: var(--text);
  font-size: 13px;
  line-height: 1.6;
  word-break: break-all;
}

.address-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.danger-button {
  border: 1px solid #ffd6d2;
  background: #fff1f0;
  color: #d93025;
}
</style>
