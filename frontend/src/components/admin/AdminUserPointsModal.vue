<template>
  <AdminModal :title="`调整积分 · ${user.nickname}`" @close="$emit('close')">
    <form @submit.prevent="handleSubmit">
      <div class="field">
        <label for="admin-points-amount">调整数量</label>
        <input
          id="admin-points-amount"
          v-model="form.amount"
          class="input"
          type="number"
          step="0.01"
          placeholder="正数增加，负数扣减"
        />
        <span class="field-help">支持最多两位小数；调整会记录到用户积分流水，备注可留空。</span>
      </div>
      <div class="field">
        <label for="admin-points-remark">备注</label>
        <input
          id="admin-points-remark"
          v-model.trim="form.remark"
          class="input"
          maxlength="200"
          placeholder="例如：活动奖励 / 手动修正"
        />
      </div>
      <div class="form-actions">
        <button class="btn btn-ghost" type="button" @click="$emit('close')">取消</button>
        <button class="btn" type="submit" :disabled="saving">
          {{ saving ? '提交中...' : '确认调整' }}
        </button>
      </div>
    </form>
  </AdminModal>
</template>

<script setup>
import { reactive } from 'vue'
import AdminModal from '../AdminModal.vue'
import { showToast } from '../../utils/toast'

defineProps({
  user: { type: Object, required: true },
  saving: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'submit'])

const form = reactive({ amount: '', remark: '' })

function handleSubmit() {
  const amountText = String(form.amount).trim()
  const amount = Number(amountText)
  if (!amountText || !Number.isFinite(amount) || amount === 0) {
    showToast('请输入非零积分', 'error')
    return
  }
  if (!/^-?\d+(\.\d{1,2})?$/.test(amountText)) {
    showToast('积分最多保留两位小数', 'error')
    return
  }
  emit('submit', { amount, remark: form.remark })
}
</script>
