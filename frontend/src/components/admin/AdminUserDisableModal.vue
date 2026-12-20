<template>
  <AdminModal :title="`禁用用户 · ${user.nickname}`" @close="$emit('close')">
    <p class="muted revoke-tip">
      禁用后该用户将无法登录；其运行中的计划会立即停止产出，未到期的收益会被取消且不会恢复（已入账收益不追回）。碎片赠送的体验计划也不会退回碎片。之后重新启用账号也不会恢复已停止的计划，需要用户重新认购。
    </p>
    <div class="form-actions">
      <button class="btn btn-ghost" type="button" :disabled="busy" @click="$emit('close')">
        取消
      </button>
      <button class="btn" type="button" :disabled="busy" @click="$emit('confirm')">
        {{ busy ? '处理中...' : '确认禁用' }}
      </button>
    </div>
  </AdminModal>
</template>

<script setup>
import AdminModal from '../AdminModal.vue'

defineProps({
  user: { type: Object, required: true },
  busy: { type: Boolean, default: false }
})
defineEmits(['close', 'confirm'])
</script>

<style scoped>
.revoke-tip {
  margin: 0;
  line-height: 1.7;
}
</style>
