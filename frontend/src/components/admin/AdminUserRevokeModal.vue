<template>
  <AdminModal :title="`撤销实名认证 · ${user.nickname}`" @close="$emit('close')">
    <p class="muted revoke-tip">
      撤销后该用户会变为“未认证”，姓名和脱敏证件号会被清空；需要重新到“个人资料与安全”提交认证，才能继续认购、兑换、充值、提现和转赠。该用户收到的体验计划赠送订单也会被撤销，赠送的星球碎片退回上级。
    </p>
    <div class="form-actions">
      <button class="btn btn-ghost" type="button" :disabled="busy" @click="$emit('close')">
        取消
      </button>
      <button class="btn" type="button" :disabled="busy" @click="$emit('confirm')">
        {{ busy ? '处理中...' : '确认撤销' }}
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
